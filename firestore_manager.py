# core/firestore_manager.py

import streamlit as st
import firebase_admin
from firebase_admin import credentials, auth, firestore

def init_firebase():
    """Firebase 앱을 초기화합니다."""
    if not firebase_admin._apps:
        try:
            # 1. secrets.toml에서 읽기 전용 인증 정보를 불러옵니다.
            secrets_dict = st.secrets["firebase_credentials"]

            # ❗️❗️❗️ 여기가 모든 문제의 해결책입니다 ❗️❗️❗️
            # 2. 읽기 전용 딕셔너리의 '복사본'을 만듭니다. 이제 이 복사본은 수정 가능합니다.
            cred_dict = dict(secrets_dict)
            
            # 3. '복사본'의 private_key를 올바르게 포맷합니다.
            cred_dict['private_key'] = cred_dict['private_key'].replace('\\n', '\n')
            
            # 4. 수정이 완료된 '복사본'으로 인증서를 생성합니다.
            cred = credentials.Certificate(cred_dict)
            firebase_admin.initialize_app(cred)
            
        except KeyError:
            st.error("Firebase 인증 정보(firebase_credentials)를 secrets.toml에서 찾을 수 없습니다.")
            st.stop()
        except Exception as e:
            st.error(f"Firebase 초기화 실패: {e}")
            st.stop()
            
    return firestore.client()

def signup_user(email, password):
    db = firestore.client()
    user = auth.create_user(email=email, password=password)
    db.collection('users').document(user.uid).set({
        'email': email,
        'preferences': {'keywords': [], 'competitors': []}
    })
    return user


def get_user_by_email(email):
    return auth.get_user_by_email(email)

def load_preferences(uid):
    db = firestore.client()
    doc = db.collection('users').document(uid).get()
    if doc.exists:
        return doc.to_dict().get('preferences', {})
    return {}

def save_preferences(uid, prefs):
    db = firestore.client()
    db.collection('users').document(uid).update({'preferences': prefs})