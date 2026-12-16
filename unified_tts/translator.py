import os
import re
from functools import lru_cache

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

MODEL_ID = os.getenv("LIBERIA_TTS_T5_MODEL", "michsethowusu/t5-small-english-kolokwa")
PREFIX = "translate English to Liberian English: "


@lru_cache(maxsize=1)
def _load(device):
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    dtype = torch.bfloat16 if str(device).startswith("cuda") else torch.float32
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_ID, dtype=dtype).to(device)
    model.eval()
    return tokenizer, model


def translate_en_to_kolokwa(text, device=None):
    text = " ".join(str(text).strip().split())
    if not text:
        return ""

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    tokenizer, model = _load(device)
    sentences = [part.strip() for part in re.findall(r"[^.?!]+[.?!]?", text) if part.strip()]
    if not sentences:
        sentences = [text]

    prompts = [f"{PREFIX}{sentence}" for sentence in sentences]
    inputs = tokenizer(
        prompts,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=256,
    ).to(device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=128,
            num_beams=2,
            early_stopping=True,
        )
    return " ".join(tokenizer.batch_decode(outputs, skip_special_tokens=True)).strip()


class Translator:
    def __init__(self, device=None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")

    def translate(self, text):
        return translate_en_to_kolokwa(text, self.device)
