# Liberia TTS

Deployable inference API for the Liberia v2 English Pocket TTS models. The service exposes two public voices:

- `le_1` — Liberian English 1, served by `michsethowusu/kolokwa_v2_110m`
- `le_2` — Liberian English 2, served by `michsethowusu/liberian_english_v2_110m`

There is no separate public `kolokwa` language and Kpelle is not exposed by this deployment. Supply a custom mono WAV with `voice_wav_base64` to clone a voice.

This repository intentionally has no supported CLI. Inference is exposed through the FastAPI service in `deploy/app.py`, which can run on Modal or in Docker.

## Text frontend

The v2 models consume raw English text. Requests are normalized before generation for:

- Cardinal and ordinal numbers, including years.
- Decimals, percentages, and time expressions.
- Currency amounts.
- Units and rates.
- Lexical abbreviations such as `Dr.`, `Mr.`, `etc.`, and `e.g.`.
- Dotted and all-caps acronyms such as `U.S.A.`, `USA`, and `ASAP`.

The normalized text is passed through Kyutai's text preparation and sentence chunking before inference. Africa G2P and IPA are not used by the deployment frontend.

## Quick start

See [DEPLOY.md](DEPLOY.md) for complete Modal and Docker instructions.

### Modal

```bash
pip install modal
modal setup
modal deploy deploy/modal_app.py
```

### Docker

```bash
docker compose up --build
```

The service listens on `http://localhost:8000`.

## Voice and model selection

| Voice | Model | Accent |
|---|---|---|
| `le_1` | `michsethowusu/kolokwa_v2_110m` | Kolokwa |
| `le_2` | `michsethowusu/liberian_english_v2_110m` | Liberian English |

If `voice_id` is omitted, the API defaults to `le_2`, so the Liberian English accent is used by default. A custom `voice_wav_base64` overrides only the prompt audio; `voice_id` still selects which model runs. To use a custom prompt with the Kolokwa accent, set `"voice_id": "le_1"`.

## API

- `GET /health` returns load status, configured models, supported languages, and validation limits.
- `GET /v1/voices` returns the two public voice IDs.
- `POST /v1/tts` returns a WAV file.
- `POST /v1/feedback` records optional feedback.
- `GET /` serves the bundled static frontend when `deploy/static` is available.

Example:

```bash
curl -X POST http://localhost:8000/v1/tts \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "The teacher told us to bring our books tomorrow.",
    "lang": "liberian_english",
    "voice_id": "le_2"
  }' \
  --output speech.wav
```

Request body:

```json
{
  "text": "At least two words are required.",
  "lang": "liberian_english",
  "voice_id": "optional public voice ID",
  "voice_wav_base64": "optional base64-encoded mono WAV",
  "seed": 2026
}
```

## Validation

The API rejects requests that are likely to produce unstable output:

- Empty text.
- Fewer than two words. Single-word synthesis is disabled.
- More than 500 characters.
- Unsupported languages, including `kolokwa` and `kpelle`.
- Voices that do not belong to `liberian_english`.
- Custom voice prompts that are not readable WAV, are not mono, or are outside 1–15 seconds.

The demo page applies the same two-word minimum before calling the API.

## Models

The deployment loads two public checkpoints:

| Voice | Model repository | Role |
|---|---|---|
| `le_1` | `michsethowusu/kolokwa_v2_110m` | Kolokwa-accent v2 student |
| `le_2` | `michsethowusu/liberian_english_v2_110m` | Liberian English v2 student |

Model files are cached under `LIBERIA_TTS_KOLOKWA_MODEL_DIR` and `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR` on first startup. Set `HF_TOKEN` if either repository is private.

`michsethowusu/liberian_english_v2_110m` is expected to be the published Liberian English v2 student once training completes. Override `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO` to test a different checkpoint.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LIBERIA_TTS_KOLOKWA_MODEL_REPO` | `michsethowusu/kolokwa_v2_110m` | Hugging Face repo for Kolokwa v2 student |
| `LIBERIA_TTS_KOLOKWA_MODEL_DIR` | `/models/kolokwa_v2_110m` | Local Kolokwa model cache |
| `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO` | `michsethowusu/liberian_english_v2_110m` | Hugging Face repo for Liberian English v2 student |
| `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR` | `/models/liberian_english_v2_110m` | Local Liberian English model cache |
| `LIBERIA_TTS_VOICE_PROMPTS_DIR` | `unified_tts/voice_prompts` | Voice prompt manifest and WAVs |
| `HF_TOKEN` | unset | Optional; required only if a model repo is private |
| `LIBERIA_TTS_FEEDBACK_PATH` | `/data/feedback.jsonl` | Feedback log path |

## Training code

Training configs and scripts remain under `training/`. They are separate from the deployment service and are not required to run the API.

## Known limitations

The models can still be inconsistent on rare words, short phrases, and out-of-domain text. This is why the API enforces the two-word minimum and caps input length; it is not a guarantee of pronunciation quality.
