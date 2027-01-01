# ==============================================================================
# Smart Crop Health — Python FastAPI AI Inference Dockerfile (CRIT-3)
# Non-root CPU runtime compatible with Member 1's FastAPI & PyTorch dependencies
# ==============================================================================

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install CPU-only PyTorch wheels first to avoid multi-GB CUDA downloads in containers
COPY requirements.txt ./
RUN pip install --upgrade pip && \
    pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 torchvision==0.29.2 && \
    grep -vE '^(torch|torchvision)==' requirements.txt > /tmp/requirements-nocuda.txt && \
    pip install -r /tmp/requirements-nocuda.txt && \
    rm -f /tmp/requirements-nocuda.txt

COPY app ./app
COPY model_registry.json ./model_registry.json

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser && \
    chown -R appuser:appgroup /app

USER appuser

ENV AI_SERVICE_HOST=0.0.0.0 \
    AI_SERVICE_PORT=8000 \
    AI_DEVICE=cpu

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"AI_SERVICE_PORT\", \"8000\")}/health').read()" || exit 1

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${AI_SERVICE_PORT:-8000}"]
