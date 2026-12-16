import os
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]

KOLOKWA_MODEL = os.environ.get(
    "LIBERIA_TTS_KOLOKWA_MODEL_REPO", "michsethowusu/kolokwa-tts"
)
LIBERIAN_ENGLISH_MODEL = os.environ.get(
    "LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO", "michsethowusu/liberian_english_v2_110m"
)

image = (
    modal.Image.debian_slim(python_version="3.10")
    .apt_install("libsndfile1", "ffmpeg", "curl")
    .pip_install_from_requirements(str(ROOT / "requirements.txt"))
    .env(
        {
            "PYTHONPATH": "/root:/root/deploy",
            "LIBERIA_TTS_DEVICE": "cpu",
            "LIBERIA_TTS_API_VERSION": "2.0.0",
            "HF_HOME": "/models/hf_cache",
            "LIBERIA_TTS_KOLOKWA_MODEL_REPO": KOLOKWA_MODEL,
            "LIBERIA_TTS_KOLOKWA_MODEL_DIR": "/models/kolokwa_tts",
            "LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO": LIBERIAN_ENGLISH_MODEL,
            "LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR": "/models/liberian_english_v2_110m",
        }
    )
    .add_local_dir(str(ROOT / "unified_tts"), remote_path="/root/unified_tts")
    .add_local_dir(str(ROOT / "deploy"), remote_path="/root/deploy")
)

app = modal.App("liberia-tts-demo", image=image)

model_volume = modal.Volume.from_name(
    "liberia-tts-model-vol", create_if_missing=True
)
feedback_volume = modal.Volume.from_name(
    "liberia-tts-feedback-vol", create_if_missing=True
)


@app.function(
    cpu=4,
    memory=8192,
    min_containers=int(os.environ.get("LIBERIA_TTS_MIN_CONTAINERS", "0")),
    max_containers=int(os.environ.get("LIBERIA_TTS_MAX_CONTAINERS", "2")),
    scaledown_window=60,
    timeout=600,
    secrets=[modal.Secret.from_name("liberia-tts-hf-token")],
    volumes={"/models": model_volume, "/data": feedback_volume},
)
@modal.concurrent(max_inputs=16)
@modal.asgi_app()
def api():
    from app import app as fastapi_app

    return fastapi_app
