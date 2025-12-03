# agents/news_agent.py

import os
import re
import requests
from dotenv import load_dotenv

# LangChain 관련 모듈
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_openai import AzureOpenAIEmbeddings, AzureChatOpenAI
from langchain.prompts import PromptTemplate, ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import JsonOutputParser
from langchain.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.tools import tool

load_dotenv()

# --- LLM 초기화 ---

def get_llm():
    """Azure LLM을 초기화합니다."""
    return AzureChatOpenAI(
        azure_deployment=os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT_NAME"),
        temperature=0.1,
    )

llm = get_llm()

# --- 뉴스 검색 함수 ---
def get_naver_news(query, display_count=10):
    """네이버 뉴스 API를 호출합니다."""
    client_id = os.getenv("NAVER_CLIENT_ID")
    client_secret = os.getenv("NAVER_CLIENT_SECRET")
    url = "https://openapi.naver.com/v1/search/news.json"
    headers = {"X-Naver-Client-Id": client_id, "X-Naver-Client-Secret": client_secret}
    params = {"query": query, "display": display_count, "sort": "sim"}
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response.json().get('items', [])
    except requests.exceptions.RequestException:
        return []

def get_international_news(query, page_size=20):
    """NewsAPI를 사용하여 해외 뉴스를 호출합니다."""
    api_key = os.getenv("NEWS_API_KEY")
    if not api_key:
        print("Warning: NEWS_API_KEY가 설정되지 않았습니다. 해외 뉴스 검색을 건너뜁니다.")
        return []

    url = "https://newsapi.org/v2/everything"
    params = {
        'q': query,
        'pageSize': page_size,
        'apiKey': api_key,
        'language': 'en',
        'sortBy': 'relevancy'
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        articles = response.json().get('articles', [])
        return [
            {
                'title': article.get('title'),
                'link': article.get('url'),
                'description': article.get('description') or "내용 요약 없음"
            } for article in articles
        ]
    except requests.exceptions.RequestException as e:
        print(f"NewsAPI 호출 중 오류 발생: {e}")
        return []


# --- 에이전트가 사용할 도구(Tool) 정의 ---
@tool
def analyze_news_topic(topic_and_question: str) -> str:
    """
    최신 뉴스, 시사, 특정 주제에 대한 심층 분석이 필요할 때 사용합니다.
    입력값은 분석할 '주제'와 사용자의 '질문'을 모두 포함해야 합니다.
    예: 'topic: 삼성전자 HBM 경쟁, question: 최근 동향과 미래 전망을 알려줘'
    """
    # 1. 멀티 쿼리 생성 (한/영 동시 번역)
    parser = JsonOutputParser()
    
    ### 여기가 수정된 부분입니다 ###
    # PromptTemplate.from_template()의 첫 번째 인자로 template 문자열을 바로 전달합니다.
    prompt = PromptTemplate.from_template(
        """
        You are a search query generator. Based on the user's request, generate a JSON list of 3 search query objects.
        Each object must contain two keys: 'korean' for a Korean query and 'english' for an English query.

        Example Request: 'AI 반도체 최신 동향'
        Example Output:
        [
            {{"korean": "AI 반도체 최신 동향", "english": "latest trends in AI semiconductors"}},
            {{"korean": "엔비디아 H100 성능", "english": "Nvidia H100 performance"}},
            {{"korean": "삼성전자 AI 칩 개발", "english": "Samsung Electronics AI chip development"}}
        ]

        User's Request: {request}
        {format_instructions}
        """,
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    query_chain = prompt | llm | parser

    try:
        translated_queries = query_chain.invoke({"request": topic_and_question})
    except Exception as e:
        print(f"쿼리 생성 실패: {e}")
        translated_queries = [{"korean": topic_and_question, "english": topic_and_question}]

    # 2. 뉴스 수집 (한/영 교차 검색)
    all_news = []
    seen_links = set()

    print(f"교차 검색 시작: {translated_queries}")
    for t_query in translated_queries:
        korean_query = t_query.get('korean')
        english_query = t_query.get('english')

        if korean_query:
            for item in get_naver_news(korean_query, 15):
                if item.get('link') and item['link'] not in seen_links:
                    if item.get('title') and item.get('description'):
                        all_news.append(item)
                        seen_links.add(item['link'])
        
        if english_query:
            for item in get_international_news(english_query, 15):
                if item.get('link') and item['link'] not in seen_links:
                    if item.get('title') and item.get('description'):
                        all_news.append(item)
                        seen_links.add(item['link'])

    if not all_news:
        return "관련 뉴스를 찾지 못했습니다. 국내 및 해외 소스를 모두 확인했으나, 유의미한 정보를 찾을 수 없었습니다."

    # 3. 하이브리드 검색 및 답변 생성
    print(f"총 {len(all_news)}개의 뉴스 기사로 분석을 시작합니다.")
    docs = [Document(page_content=f"제목: {item['title']}\n\n요약: {re.sub(re.compile('<.*?>'), '', item['description'])}", metadata={"source": item['link'], "title": item['title']}) for item in all_news]
    chunks = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100).split_documents(docs)

    if not chunks:
        return "뉴스 내용이 부족하여 답변을 생성할 수 없습니다."

    bm25_retriever = BM25Retriever.from_documents(chunks)
    embeddings = AzureOpenAIEmbeddings(azure_deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME"), chunk_size=1)
    vectorstore = Chroma.from_documents(documents=chunks, embedding=embeddings)
    ensemble_retriever = EnsembleRetriever(retrievers=[bm25_retriever, vectorstore.as_retriever(search_kwargs={"k": 7})], weights=[0.5, 0.5])

    retrieved_docs = ensemble_retriever.invoke(topic_and_question)
    context_str = "\n\n".join([doc.page_content for doc in retrieved_docs])

    rag_prompt = PromptTemplate.from_template(
        """
        You are an AI news analyst. Answer the user's [Question] based *only* on the provided [News Context].
        Provide a comprehensive answer in Korean. If the context is insufficient, say so honestly.

        [News Context]: {context}
        [Question]: {question}
        Answer (Korean):
        """
    )
    rag_chain = rag_prompt | llm
    answer = rag_chain.invoke({"context": context_str, "question": topic_and_question}).content

    sources = {doc.metadata['source']: doc.metadata['title'] for doc in retrieved_docs}.items()
    source_links = "\n\n---\n**📚 참고 문서:**\n" + "\n".join([f'- <a href="{source}" target="_blank">{title}</a>' for source, title in sources])
    return answer + source_links

# --- 에이전트 생성 함수 ---
def create_agent_executor():
    """에이전트와 실행기를 생성합니다."""
    tools = [analyze_news_topic]
    
    agent_prompt = ChatPromptTemplate.from_messages([
        ("system", """
        You are a helpful AI assistant named 'NewsBot'.
        - For any question that requires up-to-date information, news analysis, or deep dives into a topic, you MUST use the 'analyze_news_topic' tool.
        - For simple greetings or conversations, answer directly.
        - Always respond in Korean.
        """),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
    
    agent = create_openai_tools_agent(llm, tools, agent_prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=True)