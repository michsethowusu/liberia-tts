---
title: Liberia Speech Studio
emoji: 🎙️
colorFrom: blue
colorTo: purple
sdk: static
pinned: true
license: cc-by-nc-4.0
short_description: Bundled TTS frontend for Liberian English
---

# Liberia Speech Studio

Bundled frontend for the Liberia v2 English deployment.

The deployment API exposes Liberian English with two baked-in voices:

- `le_1` — **Liberian English 1 (Kolokwa accent)**: served by the Kolokwa v2 student model.
- `le_2` — **Liberian English 2**: served by the Liberian English v2 student model.

If `voice_id` is omitted, the API defaults to `le_2`, so the Liberian English accent is used by default. A custom `voice_wav_base64` overrides only the prompt audio; `voice_id` still selects which model runs. To use a custom prompt with the Kolokwa accent, set `"voice_id": "le_1"`.

There is no separate public `kolokwa` language. Users can supply a custom mono WAV for voice cloning.

Repository: https://github.com/michsethowusu/liberia-tts
