# Deployment Guide

This repository deploys one FastAPI inference service with two public languages:

| Language | Voices | Model repo | Frontend |
|---|---|---|---|
| `kolokwa` | `ko_1` (default), `ko_2` | `michsethowusu/kolokwa-tts` | T5 translation by default (`translate` can bypass) → `kyutai_text_v2` |
| `liberian_english` | `le_2` (default) | `michsethowusu/liberian_english_v2_110m` | `kyutai_text_v2` |

For `kolokwa`, Standard English input is translated to Kolokwa with `michsethowusu/t5-small-english-kolokwa` before synthesis by default; pass `translate: false` to bypass T5 and send text already in Kolokwa directly to the model. For `liberian_english`, the input text is synthesized directly.

A custom mono WAV can be supplied via `voice_wav_base64`; it overrides only the prompt audio, not the selected model.

## Prerequisites

- The model repositories `michsethowusu/kolokwa-tts`, `michsethowusu/liberian_english_v2_110m`, and `michsethowusu/t5-small-english-kolokwa` must be accessible.
- Either a Modal account, or Docker with Docker Compose.
- No Hugging Face token is required if all repositories are public.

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
LIBERIA_TTS_KOLOKWA_MODEL_REPO=michsethowusu/kolokwa-tts \
LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO=michsethowusu/liberian_english_v2_110m \
LIBERIA_TTS_T5_MODEL=michsethowusu/t5-small-english-kolokwa \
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
modal app stop liberia-tts-demo
```

The Modal app stores model files in `liberia-tts-model-vol` and feedback in `liberia-tts-feedback-vol`. `HF_HOME` is set to `/models/hf_cache` on the model volume so the T5 translator is cached between cold starts.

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

First startup downloads both models and the T5 translator into the mounted cache. Startup can take several minutes. The container health check allows 180 seconds before it starts failing.

### Run without Docker

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export LIBERIA_TTS_KOLOKWA_MODEL_REPO=michsethowusu/kolokwa-tts
export LIBERIA_TTS_KOLOKWA_MODEL_DIR=./model_cache/kolokwa_tts
export LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO=michsethowusu/liberian_english_v2_110m
export LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR=./model_cache/liberian_english_v2_110m
export HF_HOME=./model_cache/hf_cache

uvicorn deploy.app:app --host 0.0.0.0 --port 8000
```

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
    "kolokwa": "michsethowusu/kolokwa-tts",
    "liberian_english": "michsethowusu/liberian_english_v2_110m"
  },
  "sample_rate": 24000,
  "voices": 3,
  "languages": ["liberian_english", "kolokwa"],
  "device": "cpu",
  "validation": {"min_words": 2, "max_chars": 500}
}
```

### `GET /v1/voices`

Returns the public voices:

- `kolokwa`: `ko_1` and `ko_2`
- `liberian_english`: `le_2`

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
| `text` | yes | At least two words, at most 500 characters. For Kolokwa, Standard English is translated by default; set `translate: false` to bypass T5 |
| `lang` | no | `liberian_english` or `kolokwa`; defaults to `liberian_english` |
| `voice_id` | no | `liberian_english`: `le_2`; `kolokwa`: `ko_1` (default) or `ko_2` |
| `voice_wav_base64` | no | Optional base64 mono WAV, 5–8 seconds. Overrides the selected voice prompt, not the model |
| `seed` | no | Optional integer seed |

Kolokwa example:

```bash
curl -X POST http://localhost:8000/v1/tts \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "What are we going to learn today?",
    "lang": "kolokwa",
    "voice_id": "ko_1",
    "seed": 2026
  }' \
  --output kolokwa-speech.wav
```

### `POST /v1/feedback`

Stores feedback as JSONL at `LIBERIA_TTS_FEEDBACK_PATH`.

## Validation rules

Requests are rejected with HTTP 400 when:

- Text is empty.
- Text contains fewer than two words.
- Text exceeds 500 characters.
- The language is not `liberian_english` or `kolokwa`.
- The voice does not belong to the selected language.
- A custom voice is not a readable WAV, is not mono, or is outside 5–8 seconds.

Single-word synthesis is blocked because the model is unpredictable on very short inputs.

## Model cache

The service downloads these files from Hugging Face for each TTS model:

- `config.yaml`
- `model.safetensors`
- `tokenizer.json`

Voice prompts ship with the repository in `unified_tts/voice_prompts`; they do not need to be downloaded from Hugging Face. The T5 translator is cached under `HF_HOME`.

Set `LIBERIA_TTS_KOLOKWA_MODEL_DIR`, `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR`, and `HF_HOME` to persistent paths. The Docker Compose file mounts `./model_cache` by default.

## Troubleshooting

- **401 or 403 from Hugging Face:** set `HF_TOKEN`, or check that the model repositories are public.
- **Kolokwa returns odd text:** confirm the input was Standard English. The API translates it to Kolokwa before synthesis; it does not apply Africa G2P or IPA.
- **Container is unhealthy during first start:** check `docker logs liberia-tts`; the first download of both models and the T5 translator can exceed the normal start period.
- **`X-Spoken-Text` header:** contains the exact text sent to the model after any Kolokwa translation step, base64-encoded.
