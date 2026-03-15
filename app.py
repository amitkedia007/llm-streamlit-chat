# app.py
import streamlit as st
from services.ollama_client import generate_response, stream_generate, get_reasoning
from utils.chat_history import (
    init_chat_state,
    add_user_message,
    add_assistant_message,
    save_session,
    load_session,
    list_sessions,
    clear_current
)
from services.monitor import start_metrics_server

# start metrics server (port check prevents multiple starts)
try:
    start_metrics_server(port=8001, collect_interval=5)
    print("Metrics server attempted to start")
except Exception as e:
    print(f"Could not start metrics server: {e}")

st.set_page_config(page_title="Local LLM Chat", page_icon="🤖", layout="wide")
st.title("Your Personal AI Assistant  🤖")

# initialize session data
init_chat_state()

# Sidebar: sessions management
with st.sidebar:
    st.header("Conversations")
    session_name = st.text_input("New session name", value="")
    if st.button("Save current as session"):
        success, msg = save_session(session_name.strip())
        st.info(msg)

    if st.button("Clear current conversation"):
        clear_current()
        st.rerun()

    st.markdown("**Saved sessions**")
    sessions = list_sessions()
    if sessions:
        for s in sessions:
            if st.button(f"Load: {s}"):
                load_session(s)
                st.rerun()
            st.caption(s)

    st.markdown("---")
    st.write("Current session:")
    st.markdown(f"**{st.session_state.current_session}**")

# Main chat area
chat_container = st.container()

def render_messages():
    for message in st.session_state.messages:
        role = message.get("role", "user")
        content = message.get("content", "")
        # Use Streamlit chat components if available
        try:
            with st.chat_message(role):
                st.markdown(content)
        except Exception:
            # fallback
            st.write(f"**{role}**: {content}")

render_messages()

# Input
user_input = st.chat_input("Ask something...")

if user_input:
    # Add user message
    add_user_message(user_input)
    st.rerun()  # rerender quickly so user's message appears

# Re-check if we have an un-answered user message (last message role user but no subsequent assistant)
def needs_response():
    if not st.session_state.messages:
        return False
    last = st.session_state.messages[-1]
    if last["role"] != "user":
        return False
    # if there is no assistant message after this user message, we must answer
    return True

if needs_response():
    prompt = st.session_state.messages[-1]["content"]

    # Show typing indicator and streaming response
    assistant_placeholder = st.empty()
    typing_indicator = st.empty()
    typing_indicator.markdown("**Assistant is typing...**")

    # We'll try streaming; if streaming yields an error, fallback to non-stream generate
    full_response = ""
    stream_error = None
    for chunk in stream_generate(prompt):
        if chunk.get("type") == "error":
            stream_error = chunk.get("text")
            break
        elif chunk.get("type") == "token":
            full_response += str(chunk.get("text", ""))
            # update UI progressively
            assistant_placeholder.markdown(full_response)
    typing_indicator.empty()  # remove typing indicator

    if stream_error:
        # fallback: single-shot generation
        assistant_placeholder.markdown(f"*Streaming failed: {stream_error} — falling back to single request...*")
        full_response = generate_response(prompt)

    # Append assistant message into session
    add_assistant_message(full_response)

    # Show final message (ensure it appears inside chat bubble)
    # Rerun to show full chat; but we can also update placeholder
    assistant_placeholder.markdown(full_response)

    # Now request a concise model reasoning summary (objective bullets)
    with st.expander("Model's reasoning (concise summary)"):
        try:
            with st.spinner("Generating reasoning..."):
                reasoning = get_reasoning(prompt + "\n\nAssistant answer:\n" + full_response)
            st.write(f"Debug: reasoning = '{reasoning}'")  # Debug line
            st.write(reasoning)
        except Exception as e:
            st.write(f"Could not fetch reasoning: {e}")

    # Optionally automatically save the session (comment/uncomment)
    # save_session(st.session_state.current_session or "autosave")