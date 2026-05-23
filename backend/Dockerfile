FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=180

WORKDIR /app

# System build deps (kept minimal — most wheels are prebuilt)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies (cached layer).
# --trusted-host keeps installs working behind TLS-intercepting proxies.
COPY requirements.txt .
RUN pip install --retries 10 \
        --trusted-host pypi.org \
        --trusted-host files.pythonhosted.org \
        --trusted-host download.pytorch.org \
        -r requirements.txt

# Pre-download the sentence-transformers model into the image so the first
# document upload doesn't pay the download cost. Non-fatal: if the build host
# cannot reach Hugging Face, the model is fetched lazily at runtime instead.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')" \
    || echo "[build] Embedding model pre-download skipped; will download on first use."

# Application source
COPY . .

RUN chmod +x entrypoint.sh

EXPOSE 8000

CMD ["./entrypoint.sh"]
