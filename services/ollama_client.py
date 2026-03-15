# services/ollama_client.py
import requests
import json
import time
from config import OLLAMA_URL, MODEL_NAME, TEMPERATURE, MAX_TOKENS
from services.monitor import REQUEST_COUNT, REQUEST_LATENCY, REQUEST_ERRORS, ASSISTANT_TOKENS
import logging

logger = logging.getLogger("ollama_client")

# Non-streaming simple call (safe fallback)
def generate_response(prompt, temperature=None, max_tokens=None):
    model = MODEL_NAME
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": TEMPERATURE if temperature is None else temperature,
        "max_tokens": MAX_TOKENS if max_tokens is None else max_tokens,
        "stream": False
    }
    start = time.time()
    status = "ok"
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=60)
        latency = time.time() - start
        REQUEST_LATENCY.labels(model=model).observe(latency)
        if r.status_code == 200:
            REQUEST_COUNT.labels(model=model, status="ok").inc()
            data = r.json()
            resp = data.get("message", {}).get("content", "")
            # update tokens counter if available: approximate by word count
            token_approx = len(resp.split())
            ASSISTANT_TOKENS.labels(model=model).inc(token_approx)
            return resp
        else:
            status = f"error_{r.status_code}"
            REQUEST_COUNT.labels(model=model, status=status).inc()
            REQUEST_ERRORS.labels(model=model).inc()
            logger.error("Ollama returned status %s: %s", r.status_code, r.text)
            return f"Error contacting model: {r.status_code}"
    except Exception as e:
        latency = time.time() - start
        REQUEST_LATENCY.labels(model=model).observe(latency)
        REQUEST_COUNT.labels(model=model, status="exception").inc()
        REQUEST_ERRORS.labels(model=model).inc()
        logger.exception("Exception while calling Ollama: %s", e)
        return f"Connection error: {e}"

# Streaming generator: yields token chunks (strings) as they arrive
def stream_generate(prompt, temperature=None, max_tokens=None):
    """
    Yields dicts of shape {"type": "token", "text": "..."} or {"type":"error","text":"..."}.
    Implementation tries to be flexible to different streaming formats.
    """
    payload = {
        "model": MODEL_NAME,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": TEMPERATURE if temperature is None else temperature,
        "max_tokens": MAX_TOKENS if max_tokens is None else max_tokens,
        "stream": True
    }

    try:
        with requests.post(OLLAMA_URL, json=payload, stream=True, timeout=120) as r:
            if r.status_code != 200:
                # fallback to non-stream error
                yield {"type": "error", "text": f"HTTP {r.status_code}: {r.text}"}
                return

            # iterate over lines (Ollama often streams JSON lines or raw text)
            for raw in r.iter_lines(decode_unicode=True):
                if raw is None:
                    continue
                line = raw.strip()
                if not line:
                    continue
                # Try parse JSON line first (robust to different stream formats)
                try:
                    data = json.loads(line)
                    # For /api/chat, token is in data["message"]["content"]
                    token = None
                    if isinstance(data, dict):
                        message = data.get("message")
                        if message and isinstance(message, dict):
                            token = message.get("content")
                        # fallback to other keys if needed
                        if token is None:
                            token = data.get("token") or data.get("response") or data.get("delta") or data.get("content")
                        # If it is a nested structure, try a few more places
                        if token is None:
                            # sometimes Ollama sends {"response":"..."} or {"choices":[{"text":"..."}]}
                            choices = data.get("choices")
                            if choices and isinstance(choices, list) and choices[0].get("text"):
                                token = choices[0]["text"]
                    if token is not None:
                        yield {"type": "token", "text": token}
                        # Increment token counter
                        ASSISTANT_TOKENS.labels(model=MODEL_NAME).inc(1)
                    else:
                        # if JSON but no known key, yield raw string
                        yield {"type": "token", "text": line}
                except json.JSONDecodeError:
                    # Not JSON — treat as plain text chunk
                    yield {"type": "token", "text": line}
    except Exception as e:
        yield {"type": "error", "text": f"Streaming connection error: {e}"}

# Request the model to produce a short, objective 'reasoning' summary (no internal chain-of-thought)
def get_reasoning(prompt):
    """
    Ask the model for a concise, numbered summary of the steps/evidence it used.
    This intentionally requests an objective summary rather than raw chain-of-thought.
    """
    reasoning_instruction = (
        "Below is the user prompt and the assistant's answer. "
        "Provide a concise, numbered summary (3-8 short bullets) of the key steps,"
        " assumptions, and the evidence or data the assistant used to arrive at the answer. "
        "Do NOT include internal chain-of-thought or private deliberations — keep it an objective summary.\n\n"
        f"User prompt:\n{prompt}\n\n"
        "Summary (numbered):"
    )

    return generate_response(reasoning_instruction, temperature=0.0, max_tokens=300)