# ui/chatbot_ui.py

import streamlit as st
from agents.news_agent import create_agent_executor
from langchain_community.chat_message_histories import StreamlitChatMessageHistory

# 에이전트 실행기는 리소스가 크므로 캐시하여 재사용
@st.cache_resource
def get_agent_executor():
    return create_agent_executor()

def show_chatbot_ui(uid):
    st.header("🤖 AI 뉴스 비서 (챗봇)")
    
    agent_executor = get_agent_executor()
    
    # 대화 메모리 설정
    msgs = StreamlitChatMessageHistory(key=f"langchain_messages_{uid}")
    if len(msgs.messages) == 0:
        msgs.add_ai_message("안녕하세요! 저는 최신 뉴스를 분석해 드리는 AI 비서입니다. 무엇이든 물어보세요.")

    # 대화 기록 표시
    for msg in msgs.messages:
        st.chat_message(msg.type).write(msg.content, unsafe_allow_html=True)

    # 사용자 입력 처리
    if user_question := st.chat_input("질문을 입력하세요..."):
        st.chat_message("human").write(user_question)
        
        with st.chat_message("ai"):
            with st.spinner("AI 에이전트가 생각 중입니다..."):
                try:
                    # 에이전트 실행
                    response = agent_executor.invoke(
                        {"input": user_question, "chat_history": msgs.messages}
                    )
                    st.write(response["output"], unsafe_allow_html=True)
                except Exception as e:
                    if "content management policy" in str(e):
                        st.error("죄송합니다. 민감한 내용이 포함되어 있어 AI 정책에 따라 답변할 수 없습니다.")
                    else:
                        st.error(f"오류가 발생했습니다: {e}")