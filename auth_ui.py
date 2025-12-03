# ui/auth_ui.py

import streamlit as st
from core.firestore_manager import signup_user, get_user_by_email

def show_auth_ui():
    """로그인 및 회원가입 UI를 표시하고 처리합니다."""
    st.sidebar.header("로그인 / 회원가입")
    choice = st.sidebar.selectbox("선택", ["로그인", "회원가입"])
    email = st.sidebar.text_input("이메일")
    password = st.sidebar.text_input("비밀번호", type="password")

    if choice == "로그인":
        if st.sidebar.button("로그인", type="primary"):
            try:
                # Firebase는 서버에서 비밀번호를 직접 확인하지 않으므로, 이메일 존재 여부만 확인합니다.
                # 실제 프로덕션에서는 클라이언트 측 SDK를 사용한 토큰 기반 인증이 필요합니다.
                user = get_user_by_email(email)
                st.session_state['logged_in'] = True
                st.session_state['user_info'] = {"uid": user.uid, "email": user.email}
                st.success("로그인 성공!")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"로그인 실패: {e}")
    else: # 회원가입
        if st.sidebar.button("회원가입", type="primary"):
            try:
                user = signup_user(email, password)
                st.session_state['logged_in'] = True
                st.session_state['user_info'] = {"uid": user.uid, "email": user.email}
                st.success("회원가입 및 로그인 성공!")
                st.rerun()
            except Exception as e:
                st.sidebar.error(f"회원가입 실패: {e}")

def show_logout_ui():
    """로그아웃 UI를 표시합니다."""
    user_info = st.session_state.get('user_info')
    st.sidebar.header(f"환영합니다, {user_info['email']}님")
    if st.sidebar.button("로그아웃"):
        st.session_state['logged_in'] = False
        st.session_state['user_info'] = None
        st.info("로그아웃되었습니다.")
        st.rerun()