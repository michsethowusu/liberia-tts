import pytest

from unified_tts.routing import (
    PUBLIC_LANGS,
    default_voice_for,
    g2p_mode_for,
    model_lang_for,
    normalize_public_lang,
    public_voice_rows,
    voices_for,
)


def test_public_languages_are_liberian_english_and_kolokwa():
    assert PUBLIC_LANGS == ("liberian_english", "kolokwa")


def test_frontend_modes():
    assert g2p_mode_for("liberian_english") == "transcript"
    assert g2p_mode_for("liberian_english", "le_2") == "transcript"
    assert g2p_mode_for("kolokwa") == "transcript"
    assert g2p_mode_for("kolokwa", "ko_1") == "transcript"
    assert g2p_mode_for("kolokwa", "ko_2") == "transcript"


def test_voices_route_to_expected_models():
    assert model_lang_for("liberian_english", "le_2") == "liberian_english"
    assert model_lang_for("kolokwa", "ko_1") == "kolokwa"
    assert model_lang_for("kolokwa", "ko_2") == "kolokwa"
    assert model_lang_for("kolokwa") == "kolokwa"


def test_default_voices():
    assert default_voice_for("liberian_english") == "le_2"
    assert default_voice_for("kolokwa") == "ko_1"
    assert voices_for("liberian_english") == ("le_2",)
    assert voices_for("kolokwa") == ("ko_1", "ko_2")


def test_legacy_languages_are_rejected():
    for lang in ("loma", "kpelle"):
        with pytest.raises(ValueError, match="unsupported"):
            normalize_public_lang(lang)


def test_invalid_voice_is_rejected():
    with pytest.raises(ValueError, match="voice_id"):
        model_lang_for("kolokwa", "ko_3")
    with pytest.raises(ValueError, match="voice_id"):
        model_lang_for("liberian_english", "le_1")


def test_public_voice_rows_expose_expected_voices():
    metadata = [
        {"id": voice_id, "wav": f"voice_prompts/{voice_id}.wav"}
        for voice_id in ("ko_1", "ko_2", "le_2")
    ]
    rows = public_voice_rows(metadata)
    assert len(rows) == 3
    assert {row["language"] for row in rows} == {"kolokwa", "liberian_english"}
    assert {row["id"] for row in rows} == {"ko_1", "ko_2", "le_2"}
    assert {row["label"] for row in rows} == {
        "Kolokwa 1",
        "Kolokwa 2",
        "Liberian English",
    }
    assert [row["id"] for row in rows if row["default"]] == ["le_2", "ko_1"]
