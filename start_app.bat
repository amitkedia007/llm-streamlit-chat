@echo off
echo Starting LLM Streamlit Chat App...

REM Activate environment
call conda activate llm_chat

REM Start Ollama in background (if not already running)
ollama serve >nul 2>&1 &

REM Start the app
streamlit run app.py

pause