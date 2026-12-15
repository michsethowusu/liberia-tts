# Deployment Guide

This repository deploys one FastAPI inference service with two Liberian English voices and two v2 student models:

| Voice | Model repo | Internal tag | Frontend |
|---|---|---|---|
| `le_1` | `michsethowusu/kolokwa_v2_110m` | `<lang:kolokwa>` | `kyutai_text_v2` |
| `le_2` | `michsethowusu/liberian_english_v2_110m` | `<lang:liberian_english>` | `kyutai_text_v2` |

Both models consume raw English text. Requests are normalized for numbers, currency, percentages, abbreviations, acronyms, and units before Kyutai text preparation and chunking. Africa G2P and IPA are not used by the deployment frontend.

`liberian_english` is the only public language. The Kolokwa accent is exposed as `le_1`; `le_2` uses the Liberian English student model. A custom mono WAV can be supplied via `voice_wav_base64` for cloning.

## Prerequisites

- The model repositories `michsethowusu/kolokwa_v2_110m` and `michsethowusu/liberian_english_v2_110m` must be accessible.
- Either a Modal account, or Docker with Docker Compose.
- No Hugging Face token is required if both repositories are public.
- `michsethowusu/liberian_english_v2_110m` is expected to be the published Liberian English v2 student. Override `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO` to test a different checkpoint.

## Option A: Modal

Install and authenticate the Modal client:

```bash
pip install modal
modal setup
```

Deploy:

```bash
modal deploy deploy/modal_app.py
```

If you use a non-default Modal profile:

```bash
MODAL_PROFILE=your-profile modal deploy deploy/modal_app.py
```

Optional overrides:

```bash
LIBERIA_TTS_KOLOKWA_MODEL_REPO=michsethowusu/kolokwa_v2_110m \
LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO=michsethowusu/liberian_english_v2_110m \
modal deploy deploy/modal_app.py
```

Modal prints the deployment URL. Test it:

```bash
curl https://YOUR-MODAL-URL/health
```

Optional tuning:

```bash
LIBERIA_TTS_MIN_CONTAINERS=0 LIBERIA_TTS_MAX_CONTAINERS=2 \
  modal deploy deploy/modal_app.py
```

Stop the app when idle:

```bash
modal app stop liberia-tts-api
```

The Modal app stores model files in `liberia-tts-model-vol` and feedback in `liberia-tts-feedback-vol`.

## Option B: Docker

Build and run with Compose:

```bash
docker compose up --build
```

Or with plain Docker:

```bash
docker build -t liberia-tts .

docker run -d \
  --name liberia-tts \
  -p 8000:8000 \
  -v "$(pwd)/model_cache:/app/model_cache" \
  liberia-tts
```

The API is available at `http://localhost:8000`.

First startup downloads both models into the mounted cache. Startup can take several minutes. The container health check allows 180 seconds before it starts failing.

### Run without Docker

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export LIBERIA_TTS_KOLOKWA_MODEL_REPO=michsethowusu/kolokwa_v2_110m
export LIBERIA_TTS_KOLOKWA_MODEL_DIR=./model_cache/kolokwa_v2_110m
export LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO=michsethowusu/liberian_english_v2_110m
export LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR=./model_cache/liberian_english_v2_110m

uvicorn deploy.app:app --host 0.0.0.0 --port 8000
```

## Voice and model selection

| Voice | Model repo | Accent |
|---|---|---|
| `le_1` | `michsethowusu/kolokwa_v2_110m` | Kolokwa |
| `le_2` | `michsethowusu/liberian_english_v2_110m` | Liberian English |

If `voice_id` is omitted, the API defaults to `le_2`, so the Liberian English accent is used by default. A custom `voice_wav_base64` overrides only the prompt audio; `voice_id` still selects which model runs. To use a custom prompt with the Kolokwa accent, set `"voice_id": "le_1"`.

## API

### `GET /health`

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "ok",
  "model": "michsethowusu/liberian_english_v2_110m",
  "models": {
    "kolokwa": "michsethowusu/kolokwa_v2_110m",
    "liberian_english": "michsethowusu/liberian_english_v2_110m"
  },
  "sample_rate": 24000,
  "voices": 2,
  "languages": ["liberian_english"],
  "device": "cpu",
  "validation": {"min_words": 2, "max_chars": 500}
}
```

### `GET /v1/voices`

Returns the two public voices: `le_1` and `le_2`.

### `POST /v1/tts`

```bash
curl -X POST http://localhost:8000/v1/tts \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "The teacher told us to bring our books tomorrow.",
    "lang": "liberian_english",
    "voice_id": "le_2",
    "seed": 2026
  }' \
  --output speech.wav
```

Request fields:

| Field | Required | Notes |
|---|---|---|
| `text` | yes | At least two words, at most 500 characters |
| `lang` | no | Defaults to `liberian_english` |
| `voice_id` | no | Defaults to `le_2` |
| `voice_wav_base64` | no | Optional base64 mono WAV, 1–15 seconds |
| `seed` | no | Optional integer seed |

### `POST /v1/feedback`

Stores feedback as JSONL at `LIBERIA_TTS_FEEDBACK_PATH`.

## Validation rules

Requests are rejected with HTTP 400 when:

- Text is empty.
- Text contains fewer than two words.
- Text exceeds 500 characters.
- The language is not `liberian_english`; `kolokwa` is rejected as a public language.
- The voice does not belong to `liberian_english`.
- A custom voice is not a readable WAV, is not mono, or is outside 1–15 seconds.

Single-word synthesis is blocked because the model is unpredictable on very short inputs.

## Model cache

The service downloads these files from Hugging Face for each model:

- `config.yaml`
- `model.safetensors`
- `tokenizer.json`

Voice prompts ship with the repository in `unified_tts/voice_prompts`; they do not need to be downloaded from Hugging Face.

Set `LIBERIA_TTS_KOLOKWA_MODEL_DIR` and `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR` to persistent paths. The Docker Compose file mounts `./model_cache` by default.

## Troubleshooting

- **401 or 403 from Hugging Face:** set `HF_TOKEN`, or check that both model repositories are public.
- **Model is missing:** confirm `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO` points at the published student checkpoint. If training is still running, use a local or temporary model repo rather than the old unified IPA checkpoint.
- **Container is unhealthy during first start:** check `docker logs liberia-tts`; the first download of both models can exceed the normal start period.
- **`X-Text-Frontend` header:** should report `kyutai_text_v2` for normal requests.
