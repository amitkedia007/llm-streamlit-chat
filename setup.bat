@echo off
echo Setting up LLM Streamlit Chat App...

REM Check if conda is installed
conda --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Conda is not installed. Please install Miniconda or Anaconda from https://docs.conda.io/en/latest/miniconda.html
    pause
    exit /b 1
)

REM Create environment if it doesn't exist
conda env list | findstr "llm_chat" >nul
if %errorlevel% neq 0 (
    echo Creating conda environment 'llm_chat'...
    conda create -n llm_chat python=3.10 -y
)

REM Activate environment and install packages
echo Activating environment and installing dependencies...
call conda activate llm_chat
pip install -r requirements.txt

REM Check if Ollama is installed
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Ollama is not installed. Please install from https://ollama.ai/download
    pause
    exit /b 1
)

REM Pull the model
echo Pulling Qwen model...
ollama pull qwen3.5:9b

echo Setup complete! Run 'start_app.bat' to launch the app.
pause