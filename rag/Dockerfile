# Arman Wellness RAG assistant — single container for Hugging Face Spaces (Docker SDK).
FROM python:3.11-slim

# Writable, predictable cache locations (HF Spaces run as a non-root user).
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/tmp/hf \
    XDG_CACHE_HOME=/tmp/.cache \
    FASTEMBED_CACHE_PATH=/tmp/fastembed \
    WEAVIATE_PERSIST=/tmp/weaviate-data \
    PORT=7860

WORKDIR /app

# System deps for embedded Weaviate / onnxruntime.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Make the cache dirs world-writable so any UID (HF assigns one) can use them.
RUN mkdir -p /tmp/hf /tmp/.cache /tmp/fastembed /tmp/weaviate-data && \
    chmod -R 777 /tmp/hf /tmp/.cache /tmp/fastembed /tmp/weaviate-data

EXPOSE 7860

CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-7860}"]
