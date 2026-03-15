# Dockerfile
FROM python:3.10-slim

# set workdir
WORKDIR /app

# system deps (settz, build essentials if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl ca-certificates git \
 && rm -rf /var/lib/apt/lists/*

# copy project files
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY . /app

# Make start.sh executable
RUN chmod +x /app/start.sh

# expose Streamlit UI and Prometheus metrics port
EXPOSE 8501 8001

# set env so streamlit does not open browser
ENV STREAMLIT_SERVER_HEADLESS=true
ENV PYTHONUNBUFFERED=1

# entrypoint: run start.sh
CMD ["/app/start.sh"]