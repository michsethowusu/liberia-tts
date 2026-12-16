FROM python:3.10-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsndfile1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV LIBERIA_TTS_KOLOKWA_MODEL_REPO=michsethowusu/kolokwa-tts \
    LIBERIA_TTS_KOLOKWA_MODEL_DIR=/app/model_cache/kolokwa_tts \
    LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO=michsethowusu/liberian_english_v2_110m \
    LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR=/app/model_cache/liberian_english_v2_110m \
    HF_HOME=/app/model_cache/hf_cache

RUN mkdir -p /app/model_cache/kolokwa_tts /app/model_cache/liberian_english_v2_110m /app/model_cache/hf_cache

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["uvicorn", "deploy.app:app", "--host", "0.0.0.0", "--port", "8000"]
