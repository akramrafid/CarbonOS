# CarbonOS — Multi-stage Production Dockerfile for FastAPI Inference & RAG Engine
FROM python:3.11-slim-bookworm AS builder

WORKDIR /build
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY inference/requirements.txt inference/constraints.txt ./
RUN pip install --no-cache-dir --user -r requirements.txt

# Final runtime image
FROM python:3.11-slim-bookworm AS runtime

WORKDIR /app
ENV PATH=/home/carbonos/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000 \
    UVICORN_WORKERS=1 \
    ESG_FAST_EMBEDDING=1 \
    ESG_DISABLE_CHROMA=1 \
    OMP_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    NUMEXPR_NUM_THREADS=1 \
    MALLOC_ARENA_MAX=2

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    curl \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-ben \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --shell /bin/bash carbonos \
    && mkdir -p /app/data/documents && chown -R carbonos /app/data

COPY --from=builder /root/.local /home/carbonos/.local
COPY --chown=carbonos:carbonos inference/ /app/inference/
COPY --chown=carbonos:carbonos factors/ /app/factors/
COPY --chown=carbonos:carbonos backend/ml_pipeline/ /app/backend/ml_pipeline/
COPY --chown=carbonos:carbonos inference/requirements.txt /app/requirements.txt

USER carbonos

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD sh -c 'curl -f http://localhost:${PORT:-8000}/api/esg/health || exit 1'

CMD ["sh", "-c", "uvicorn inference.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers ${UVICORN_WORKERS:-1} --proxy-headers"]
