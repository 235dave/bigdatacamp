# app.py

import streamlit as st
from dotenv import load_dotenv
from core.firestore_manager import init_firebase
from ui.auth_ui import show_auth_ui, show_logout_ui
from ui.dashboard_ui import show_dashboard_ui
from ui.chatbot_ui import show_chatbot_ui
from ui.settings_ui import show_settings_ui

# --- 초기 설정 ---
load_dotenv()
init_firebase()
st.set_page_config(page_title="✨ 개인화 뉴스 대시보드", layout="wide")

def main():
    """메인 애플리케이션 라우터"""
    st.title("✨ 나만의 뉴스 인텔리전스 대시보드")

    if 'logged_in' not in st.session_state:
        st.session_state['logged_in'] = False

    # 로그인 상태에 따라 다른 UI 표시
    if not st.session_state['logged_in']:
        show_auth_ui()
    else:
        show_logout_ui()
        user_info = st.session_state.get('user_info')
        
        # 탭 UI
        tab1, tab2, tab3 = st.tabs(["📊 대시보드", "🤖 AI 뉴스 비서", "⚙️ 관심사 설정"])

        with tab1:
            show_dashboard_ui(user_info['uid'])
        with tab2:
            show_chatbot_ui(user_info['uid'])
        with tab3:
            show_settings_ui(user_info['uid'])

if __name__ == "__main__":
    main()