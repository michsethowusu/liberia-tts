import os
from dataclasses import dataclass
from pathlib import Path

from .pool import TTSEnginePool


@dataclass(frozen=True)
class ModelSpec:
    name: str
    repo_id: str
    local_dir: Path


def _spec(name, repo_env, repo_default, dir_env, dir_default):
    return ModelSpec(
        name=name,
        repo_id=os.getenv(repo_env, repo_default),
        local_dir=Path(os.getenv(dir_env, dir_default)),
    )


def model_specs_from_env():
    specs = {
        "kolokwa": _spec(
            "kolokwa",
            "LIBERIA_TTS_KOLOKWA_MODEL_REPO",
            "michsethowusu/kolokwa_v2_110m",
            "LIBERIA_TTS_KOLOKWA_MODEL_DIR",
            "/models/kolokwa_v2_110m",
        ),
        "liberian_english": _spec(
            "liberian_english",
            "LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO",
            "michsethowusu/liberian_english_v2_110m",
            "LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR",
            "/models/liberian_english_v2_110m",
        ),
    }
    return specs


def ensure_model_files(spec):
    model_path = spec.local_dir / "model.safetensors"
    if model_path.exists():
        return spec.local_dir
    from huggingface_hub import snapshot_download

    spec.local_dir.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=spec.repo_id,
        repo_type="model",
        local_dir=str(spec.local_dir),
        token=os.getenv("HF_TOKEN"),
        allow_patterns=["config.yaml", "model.safetensors", "tokenizer.json", "voice_prompts/*"],
    )
    missing = [name for name in ("config.yaml", "model.safetensors", "tokenizer.json") if not (spec.local_dir / name).exists()]
    if missing:
        raise RuntimeError(f"model snapshot {spec.repo_id} is missing: {', '.join(missing)}")
    return spec.local_dir


def load_models(specs, device=None, cfg=1.0, temperature=0.3, eos_threshold=None):
    from .tts import UnifiedTTS

    engines = {}
    for name, spec in specs.items():
        model_dir = ensure_model_files(spec)
        engines[name] = UnifiedTTS.load(
            checkpoint=model_dir / "model.safetensors",
            tokenizer=model_dir / "tokenizer.json",
            base_config=model_dir / "config.yaml",
            device=device,
            cfg=cfg,
            temperature=temperature,
            eos_threshold=eos_threshold,
        )
    return TTSEnginePool(engines)
