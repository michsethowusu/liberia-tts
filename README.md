# Liberia TTS

Deployable inference API for Liberian English and Kolokwa text-to-speech.

The service exposes two public languages:

- `kolokwa` — Standard English input can be translated to Kolokwa with `michsethowusu/t5-small-english-kolokwa` (default), or T5 can be bypassed with `translate: false`; speech uses `michsethowusu/kolokwa-tts`
- `liberian_english` — Liberian English input is synthesized directly with `michsethowusu/liberian_english_v2_110m`

Supply a custom mono WAV with `voice_wav_base64` to clone a voice.

This repository intentionally has no supported CLI. Inference is exposed through the FastAPI service in `deploy/app.py`, which can run on Modal or in Docker.

## Text frontend

Liberian English and raw Kolokwa requests are normalized before generation for:

- Cardinal and ordinal numbers, including years.
- Decimals, percentages, and time expressions.
- Currency amounts.
- Units and rates.
- Lexical abbreviations such as `Dr.`, `Mr.`, `etc.`, and `e.g.`.
- Dotted and all-caps acronyms such as `U.S.A.`, `USA`, and `ASAP`.

For `lang=kolokwa`, the submitted Standard English text is first translated into Kolokwa with `michsethowusu/t5-small-english-kolokwa`; the translated text is then passed through the normalizer and Kyutai text preparation before synthesis. Africa G2P and IPA are not used by the deployment frontend.

For `lang=liberian_english`, the submitted text is used directly.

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

## Language, voice, and model selection

| Language | Voices | Model | Notes |
|---|---|---|---|
| `kolokwa` | `ko_1` (default), `ko_2` | `michsethowusu/kolokwa-tts` | Default: English → Kolokwa via T5. Set `translate: false` to bypass T5 |
| `liberian_english` | `le_2` (default) | `michsethowusu/liberian_english_v2_110m` | Liberian English v2 student |

Omitting `voice_id` selects the default for the selected language. A custom `voice_wav_base64` overrides only the prompt audio; `lang` still selects which model runs.

## API

- `GET /health` returns load status, configured models, supported languages, and validation limits.
- `GET /v1/voices` returns the public voice IDs.
- `POST /v1/tts` returns a WAV file.
- `POST /v1/feedback` records optional feedback.
- `GET /` serves the bundled static frontend when `deploy/static` is available.

Example:

```bash
curl -X POST http://localhost:8000/v1/tts \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "Business strategy matters.",
    "lang": "kolokwa",
    "voice_id": "ko_1"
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

For Kolokwa, submit Standard English text to use T5 translation (`translate: true`, default). Set `translate: false` to bypass T5 and send text already in Kolokwa directly to the model.

## Validation

The API rejects requests that are likely to produce unstable output:

- Empty text.
- Fewer than two words. Single-word synthesis is disabled.
- More than 500 characters.
- Unsupported languages.
- Voices that do not belong to the selected language.
- Custom voice prompts that are not readable WAV, are not mono, or are outside 5–8 seconds.

The demo page applies the same two-word minimum before calling the API.

## Models

The deployment loads two public checkpoints:

| Language | Model repository | Role |
|---|---|---|
| `kolokwa` | `michsethowusu/kolokwa-tts` | Existing Kolokwa Pocket TTS model |
| `liberian_english` | `michsethowusu/liberian_english_v2_110m` | Liberian English v2 student |

Kolokwa translation uses:

- `michsethowusu/t5-small-english-kolokwa`

Model files are cached under `LIBERIA_TTS_KOLOKWA_MODEL_DIR`, `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR`, and `HF_HOME` on first startup. Set `HF_TOKEN` if any repository is private.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LIBERIA_TTS_KOLOKWA_MODEL_REPO` | `michsethowusu/kolokwa-tts` | Hugging Face repo for Kolokwa TTS |
| `LIBERIA_TTS_KOLOKWA_MODEL_DIR` | `/models/kolokwa_tts` | Local Kolokwa model cache |
| `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO` | `michsethowusu/liberian_english_v2_110m` | Hugging Face repo for Liberian English v2 student |
| `LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR` | `/models/liberian_english_v2_110m` | Local Liberian English model cache |
| `LIBERIA_TTS_T5_MODEL` | `michsethowusu/t5-small-english-kolokwa` | English → Kolokwa translation model |
| `LIBERIA_TTS_VOICE_PROMPTS_DIR` | `unified_tts/voice_prompts` | Voice prompt manifest and WAVs |
| `HF_TOKEN` | unset | Optional; required only if a model repo is private |
| `HF_HOME` | unset | Hugging Face cache location; set to persistent storage in deployments |
| `LIBERIA_TTS_FEEDBACK_PATH` | `/data/feedback.jsonl` | Feedback log path |

## Training code

Training configs and scripts remain under `training/`. They are separate from the deployment service and are not required to run the API.

## Known limitations

The models can still be inconsistent on rare words, short phrases, and out-of-domain text. Kolokwa translation quality depends on the T5 translator. A two-word minimum and 500-character cap are enforced to reduce unstable generations, but they are not a guarantee of pronunciation quality.
