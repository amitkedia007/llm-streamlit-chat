# services/monitor.py
import time
import threading
import psutil
from prometheus_client import start_http_server, Counter, Gauge, Histogram
import logging
from logging import handlers
import os
import socket

# Try to import NVIDIA NVML (nvidia-ml-py3)
try:
    import pynvml
    pynvml.nvmlInit()
    NVML_AVAILABLE = True
except Exception:
    NVML_AVAILABLE = False

# Prometheus metrics
REQUEST_COUNT = Counter("llm_requests_total", "Total number of LLM requests", ["model", "status"])
REQUEST_LATENCY = Histogram("llm_request_latency_seconds", "Latency for LLM requests", ["model"])
REQUEST_ERRORS = Counter("llm_request_errors_total", "Total number of request errors", ["model"])
ASSISTANT_TOKENS = Counter("llm_assistant_tokens_total", "Total tokens emitted by assistant", ["model"])

# System/GPU metrics (gauges)
SYSTEM_CPU = Gauge("system_cpu_percent", "System CPU percent")
SYSTEM_MEM = Gauge("system_memory_used_bytes", "System memory used in bytes")
GPU_UTIL = Gauge("gpu_util_percent", "GPU utilization percent", ["gpu_index"])
GPU_MEM_USED = Gauge("gpu_memory_used_bytes", "GPU memory used in bytes", ["gpu_index"])
GPU_MEM_TOTAL = Gauge("gpu_memory_total_bytes", "GPU memory total in bytes", ["gpu_index"])

# Logging
logger = logging.getLogger("monitor")
logger.setLevel(logging.INFO)
log_dir = os.path.join(os.getcwd(), "logs")
os.makedirs(log_dir, exist_ok=True)
fh = handlers.RotatingFileHandler(os.path.join(log_dir, "monitor.log"), maxBytes=5*1024*1024, backupCount=5)
formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
fh.setFormatter(formatter)
logger.addHandler(fh)
logger.addHandler(logging.StreamHandler())  # Add console handler


def _port_is_free(host: str, port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("", port))
        s.close()
        return True
    except OSError:
        return False


def collect_system_metrics(interval: int = 5):
    """Periodically collect system and (if available) GPU metrics."""
    while True:
        try:
            SYSTEM_CPU.set(psutil.cpu_percent(interval=None))
            mem = psutil.virtual_memory()
            SYSTEM_MEM.set(mem.used)

            if NVML_AVAILABLE:
                device_count = pynvml.nvmlDeviceGetCount()
                for i in range(device_count):
                    handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                    # util
                    util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                    mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                    GPU_UTIL.labels(gpu_index=str(i)).set(util.gpu)
                    GPU_MEM_USED.labels(gpu_index=str(i)).set(mem_info.used)
                    GPU_MEM_TOTAL.labels(gpu_index=str(i)).set(mem_info.total)
            else:
                # If NVML not available, we leave gauges unchanged
                pass

        except Exception as e:
            logger.exception("Error collecting system metrics: %s", e)

        time.sleep(interval)


def start_metrics_server(port: int = 8001, collect_interval: int = 5):
    """
    Start a simple thread that exposes /metrics and collects system metrics.
    Call this once at app startup.
    """
    try:
        host = "0.0.0.0"
        if not _port_is_free(host, port):
            logger.info("Metrics port %s already in use — skipping start_http_server()", port)
        else:
            start_http_server(port, addr=host)
            logger.info("Prometheus metrics server started at http://%s:%s/metrics", host, port)
    except OSError as e:
        logger.exception("Could not start metrics server (port %s): %s", port, e)
        return

    t = threading.Thread(target=collect_system_metrics, args=(collect_interval,), daemon=True)
    t.start()
    logger.info("System metrics collection thread started (interval %ss)", collect_interval)