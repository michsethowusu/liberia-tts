from unified_tts.deployment import model_specs_from_env


def test_model_specs_default_to_dual_v2_models(monkeypatch):
    for name in (
        "LIBERIA_TTS_KOLOKWA_MODEL_REPO",
        "LIBERIA_TTS_KOLOKWA_MODEL_DIR",
        "LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO",
        "LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR",
    ):
        monkeypatch.delenv(name, raising=False)

    specs = model_specs_from_env()

    assert set(specs) == {"kolokwa", "liberian_english"}
    assert specs["kolokwa"].repo_id == "michsethowusu/kolokwa_v2_110m"
    assert specs["liberian_english"].repo_id == "michsethowusu/liberian_english_v2_110m"
    assert str(specs["kolokwa"].local_dir).endswith("kolokwa_v2_110m")
    assert str(specs["liberian_english"].local_dir).endswith("liberian_english_v2_110m")


def test_model_specs_can_be_overridden(monkeypatch, tmp_path):
    monkeypatch.setenv("LIBERIA_TTS_KOLOKWA_MODEL_REPO", "example/kolokwa")
    monkeypatch.setenv("LIBERIA_TTS_KOLOKWA_MODEL_DIR", str(tmp_path / "kolokwa"))
    monkeypatch.setenv("LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_REPO", "example/lei")
    monkeypatch.setenv("LIBERIA_TTS_LIBERIAN_ENGLISH_MODEL_DIR", str(tmp_path / "lei"))

    specs = model_specs_from_env()

    assert specs["kolokwa"].repo_id == "example/kolokwa"
    assert specs["kolokwa"].local_dir == tmp_path / "kolokwa"
    assert specs["liberian_english"].repo_id == "example/lei"
    assert specs["liberian_english"].local_dir == tmp_path / "lei"
