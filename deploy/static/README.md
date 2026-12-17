---
title: Liberia Speech Studio
emoji: 🎙️
colorFrom: blue
colorTo: purple
sdk: static
pinned: true
license: cc-by-nc-4.0
short_description: Interactive Liberian English and Kolokwa TTS demo
---

# Liberia Speech Studio

Interactive demo for the Liberia TTS deployment.

The Space calls the public Modal API at:

```text
POST https://michaelseth70--liberia-tts-demo-api.us-east.modal.run/v1/tts
```

No authentication is required. The interface can generate from built-in voices or from a user-uploaded mono WAV prompt. Synthesized audio can be downloaded from the player.

## Languages and voices

| Language | Voices | Notes |
|---|---|---|
| `kolokwa` | `ko_1` (default), `ko_2` | Default: Standard English is translated to Kolokwa with `michsethowusu/t5-small-english-kolokwa`, then spoken with `michsethowusu/kolokwa-tts`. Set `translate: false` to bypass T5 |
| `liberian_english` | `le_2` (default) | Spoken directly with `michsethowusu/liberian_english_v2_110m` |

Omitting `voice_id` selects the default for the selected language.

## API examples

Default Kolokwa (Standard English input, T5 translation on):

```bash
curl -X POST https://michaelseth70--liberia-tts-demo-api.us-east.modal.run/v1/tts \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "Business strategy matters.",
    "lang": "kolokwa",
    "voice_id": "ko_1",
    "translate": true,
    "seed": 2026
  }' --output speech.wav
```

Bypass T5 (text already in Kolokwa):

```bash
curl -X POST https://michaelseth70--liberia-tts-demo-api.us-east.modal.run/v1/tts \
  -H 'Content-Type: application/json' \
  -d '{
    "text": "Wetin dey happen today?",
    "lang": "kolokwa",
    "voice_id": "ko_1",
    "translate": false
  }' --output speech.wav
```

Fields:

- `text` — required, 2+ words, max 500 characters
- `lang` — optional, `kolokwa` or `liberian_english`; defaults to `liberian_english`
- `voice_id` — optional: `ko_1`, `ko_2`, or `le_2`
- `voice_wav_base64` — optional base64 mono WAV, 5–8 seconds, max 10 MB
- `translate` — optional, Kolokwa only. Default `true`. `false` bypasses T5 and sends text directly to the Kolokwa model
- `seed` — optional integer for reproducible generation

Repository: https://github.com/michsethowusu/liberia-tts
