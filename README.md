# LLM Streamlit Chat App

A local chat application with Qwen LLM, featuring streaming responses, session management, and monitoring.

## Prerequisites
- Windows 10/11
- Miniconda or Anaconda installed
- Ollama installed from https://ollama.ai/download
- (Optional) Docker Desktop for monitoring

## Quick Setup
1. Download or clone this repository.
2. Run `setup.bat` to install dependencies and pull the model.
3. Run `start_app.bat` to launch the app.

## Manual Setup (Alternative)
1. Install Miniconda: https://docs.conda.io/en/latest/miniconda.html
2. Install Ollama: https://ollama.ai/download
3. Create environment: `conda create -n llm_chat python=3.10`
4. Activate: `conda activate llm_chat`
5. Install packages: `pip install -r requirements.txt`
6. Pull model: `ollama pull qwen3.5:9b`
7. Run app: `streamlit run app.py`

## Features
- Streaming chat responses
- Save/load chat sessions
- Model reasoning summaries
- Prometheus metrics and Grafana dashboards (optional)

## Monitoring Setup (Optional)
- Run `docker-compose up -d` for Prometheus and Grafana.
- Access Grafana at http://localhost:3000 (admin/admin).
- Add Prometheus data source and create dashboards.

## Usage
- Open http://localhost:8501 in your browser.
- Chat with the AI, save sessions, and monitor performance.

## Troubleshooting
- Ensure Ollama is running: `ollama serve`
- Check ports: 8501 (app), 8000 (metrics), 9090 (Prometheus), 3000 (Grafana)
- Logs in `logs/` directory