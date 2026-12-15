import pytest

from unified_tts.pool import TTSEnginePool


class DummyEngine:
    def __init__(self, sample_rate=24000):
        self.sample_rate = sample_rate
        self.device = "cpu"
        self._states = {}

    def generate(self, text, lang, **kwargs):
        return {"audio": text, "lang": lang, "kwargs": kwargs}


def test_pool_routes_to_the_requested_language():
    pool = TTSEnginePool(
        {
            "kolokwa": DummyEngine(),
            "liberian_english": DummyEngine(),
        }
    )

    assert pool.sample_rate == 24000
    assert pool.generate("hello", "kolokwa")["lang"] == "kolokwa"
    assert pool.generate("hello", "liberian_english")["lang"] == "liberian_english"


def test_pool_rejects_unknown_language():
    pool = TTSEnginePool({"kolokwa": DummyEngine()})

    with pytest.raises(ValueError, match="no model loaded"):
        pool.generate("hello", "kpelle")


def test_pool_requires_at_least_one_engine():
    with pytest.raises(ValueError, match="at least one"):
        TTSEnginePool({})


def test_pool_rejects_mismatched_sample_rates():
    with pytest.raises(ValueError, match="sample rates"):
        TTSEnginePool(
            {
                "kolokwa": DummyEngine(24000),
                "liberian_english": DummyEngine(16000),
            }
        )


def test_pool_releases_voice_cache():
    engine = DummyEngine()
    engine._states["prompt.wav"] = object()
    pool = TTSEnginePool({"kolokwa": engine})

    pool.release_voice("prompt.wav")

    assert engine._states == {}
