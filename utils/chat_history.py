
# utils/chat_history.py
import streamlit as st
from copy import deepcopy
import json
from services.logger_db import persist_session

def init_chat_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []  # current conversation (list of {"role","content"})
    if "sessions" not in st.session_state:
        st.session_state.sessions = {}  # name -> list-of-messages
    if "current_session" not in st.session_state:
        st.session_state.current_session = "unsaved"

def add_user_message(message):
    init_chat_state()
    st.session_state.messages.append({"role": "user", "content": message})

def add_assistant_message(message):
    init_chat_state()
    st.session_state.messages.append({"role": "assistant", "content": message})

def save_session(name):
    init_chat_state()
    if not name:
        return False, "Session name is empty."
    # deep copy messages to avoid mutation
    st.session_state.sessions[name] = deepcopy(st.session_state.messages)
    st.session_state.current_session = name
    # Persist to DB
    messages_json = json.dumps(st.session_state.messages)
    persist_session(name, messages_json)
    return True, f"Saved session '{name}'."

def load_session(name):
    init_chat_state()
    if name not in st.session_state.sessions:
        return False, f"No session named '{name}'."
    st.session_state.messages = deepcopy(st.session_state.sessions[name])
    st.session_state.current_session = name
    return True, f"Loaded session '{name}'."

def list_sessions():
    init_chat_state()
    return list(st.session_state.sessions.keys())

def clear_current():
    init_chat_state()
    st.session_state.messages = []
    st.session_state.current_session = "unsaved"