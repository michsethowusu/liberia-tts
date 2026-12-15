class TTSEnginePool:
    def __init__(self, engines, sample_rate=None):
        engines = dict(engines)
        if not engines:
            raise ValueError("at least one TTS engine is required")
        rates = {getattr(engine, "sample_rate", None) for engine in engines.values()}
        rates.discard(None)
        if len(rates) > 1:
            raise ValueError(f"models use inconsistent sample rates: {sorted(rates)}")
        self.engines = engines
        self.sample_rate = sample_rate or (rates.pop() if rates else None)

    @property
    def device(self):
        return next(iter(self.engines.values())).device

    def model_keys(self):
        return tuple(self.engines)

    def generate(self, text, lang, **kwargs):
        key = str(lang).strip().lower().replace("-", "_").replace(" ", "_")
        try:
            engine = self.engines[key]
        except KeyError:
            available = ", ".join(sorted(self.engines))
            raise ValueError(f"no model loaded for {lang!r}; available models: {available}") from None
        return engine.generate(text, lang, **kwargs)

    def release_voice(self, voice):
        for engine in self.engines.values():
            states = getattr(engine, "_states", None)
            if states is not None:
                states.pop(str(voice), None)
