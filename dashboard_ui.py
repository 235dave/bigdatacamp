# ui/dashboard_ui.py

import streamlit as st
from core.firestore_manager import load_preferences
from agents.news_agent import analyze_news_topic

def show_dashboard_ui(uid):
    st.header("📊 맞춤형 뉴스 대시보드")
    
    # ❗️❗️❗️ 여기가 수정된 부분입니다 ❗️❗️❗️
    with st.spinner("사용자 설정 정보를 불러오는 중..."):
        try:
            user_prefs = load_preferences(uid)
        except Exception as e:
            st.error(f"설정 정보를 불러오는 데 실패했습니다: {e}")
            user_prefs = None # 실패 시 None으로 설정
            st.stop()

    # 관심사가 등록된 경우
    if user_prefs and user_prefs.get('keywords'):
        keywords_str = ", ".join(user_prefs['keywords'])
        st.subheader(f"'{keywords_str}' 관련 오늘의 브리핑")

        if st.button("오늘의 맞춤 뉴스 생성하기", type="primary"):
            with st.spinner("AI가 오늘의 맞춤 뉴스를 분석 중입니다..."):
                dashboard_question = f"내 주요 관심사인 '{keywords_str}'에 대한 최신 동향을 종합적으로 요약하고, 가장 중요한 뉴스 3가지를 상세히 설명해줘."
                try:
                    report = analyze_news_topic(dashboard_question)
                    st.markdown(report, unsafe_allow_html=True)
                except Exception as e:
                    if "content management policy" in str(e):
                        st.error("뉴스 내용에 민감한 정보가 포함되어 있어 Azure AI 정책에 따라 분석을 중단했습니다.")
                    else:
                        st.error(f"분석 중 오류 발생: {e}")
    
    # 관심사가 등록되지 않은 경우
    else:
        st.info("아직 등록된 관심사가 없습니다. '관심사 설정' 탭에서 키워드를 등록하시거나, 아래에서 일회성 분석을 이용해보세요.")
        
        one_time_topic = st.text_input("분석하고 싶은 주제를 입력하세요", placeholder="예: 글로벌 반도체 공급망 이슈")
        if st.button("일회성 리포트 생성"):
            if one_time_topic:
                with st.spinner(f"'{one_time_topic}' 주제로 리포트를 생성 중입니다..."):
                    try:
                        report = analyze_news_topic(one_time_topic)
                        st.markdown(report, unsafe_allow_html=True)
                    except Exception as e:
                        st.error(f"분석 중 오류 발생: {e}")
            else:
                st.warning("분석할 주제를 입력해주세요.")