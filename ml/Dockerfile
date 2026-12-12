FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    HF_HOME=/app/.cache/huggingface \
    HF_HUB_CACHE=/app/.cache/huggingface/hub \
    PADDLEX_HOME=/app/.cache/paddlex \
    LOANTRACK_PADDLE_PYTHON=/opt/loantrack-paddle/bin/python

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 libgomp1 libsm6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Isolated Torch/API virtualenv
RUN python -m venv /opt/loantrack-torch && \
    /opt/loantrack-torch/bin/pip install --no-cache-dir --upgrade pip && \
    /opt/loantrack-torch/bin/pip install --no-cache-dir \
    fastapi uvicorn python-multipart pydantic \
    torch --index-url https://download.pytorch.org/whl/cpu && \
    /opt/loantrack-torch/bin/pip install --no-cache-dir \
    sentence-transformers scikit-learn joblib numpy pandas \
    opencv-python-headless pillow imagehash rapidfuzz pypdfium2 pyyaml \
    "psycopg[binary]" google-cloud-storage

# Isolated PaddleOCR CPU virtualenv
RUN python -m venv /opt/loantrack-paddle && \
    /opt/loantrack-paddle/bin/pip install --no-cache-dir --upgrade pip && \
    /opt/loantrack-paddle/bin/pip install --no-cache-dir \
    paddlepaddle==3.2.0 paddleocr==3.8.0 opencv-python-headless pillow pypdfium2

COPY ml/ /app/ml/

# Pre-warm MiniLM embedder cache at build time
RUN /opt/loantrack-torch/bin/python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

EXPOSE 8080
CMD ["sh", "-c", "/opt/loantrack-torch/bin/uvicorn ml.src.api.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
