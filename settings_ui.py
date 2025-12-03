# ui/settings_ui.py

import streamlit as st
from core.firestore_manager import load_preferences, save_preferences

def show_settings_ui(uid):
    """사용자 관심사 설정 UI를 표시합니다."""
    st.header("⚙️ 내 관심사 설정")
    st.markdown("분석하고 싶은 키워드와 경쟁사를 등록해주세요. AI가 이 정보를 바탕으로 맞춤형 분석을 제공합니다.")
    
    current_prefs = load_preferences(uid)
    keywords = st.text_area("관심 키워드 (쉼표로 구분)", value=", ".join(current_prefs.get('keywords', [])))
    competitors = st.text_area("관심 경쟁사 (쉼표로 구분)", value=", ".join(current_prefs.get('competitors', [])))
    
    if st.button("저장하기", key="save_prefs", type="primary"):
        new_prefs = {
            'keywords': [k.strip() for k in keywords.split(',') if k.strip()],
            'competitors': [c.strip() for c in competitors.split(',') if c.strip()]
        }
        save_preferences(uid, new_prefs)
        st.success("관심사 정보가 저장되었습니다!")