import os
import re
from functools import lru_cache

import torch
from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer
from transformers import AutoModelForSeq2SeqLM, BatchEncoding

MODEL_ID = os.getenv("LIBERIA_TTS_T5_MODEL", "michsethowusu/t5-small-english-kolokwa")
PREFIX = "translate English to Liberian English: "


class _Tok:
    def __init__(self, tok: Tokenizer):
        self.tok = tok
        pad = tok.token_to_id("<pad>")
        eos = tok.token_to_id("</s>")
        self.pad_token_id = 0 if pad is None else pad
        self.eos_token_id = 1 if eos is None else eos

    def __call__(self, texts, return_tensors="pt", padding=True, truncation=True, max_length=256):
        if isinstance(texts, str):
            texts = [texts]
        encs = [self.tok.encode(t).ids[:max_length] if truncation else self.tok.encode(t).ids for t in texts]
        encs = [e + [self.eos_token_id] if not e or e[-1] != self.eos_token_id else e for e in encs]
        max_len = max(len(e) for e in encs) if padding else len(encs[0])
        ids, attn = [], []
        for e in encs:
            pad_len = max_len - len(e)
            ids.append(e + [self.pad_token_id] * pad_len)
            attn.append([1] * len(e) + [0] * pad_len)
        return BatchEncoding({
            "input_ids": torch.tensor(ids, dtype=torch.long),
            "attention_mask": torch.tensor(attn, dtype=torch.long),
        })

    def batch_decode(self, outputs, skip_special_tokens=True):
        out = []
        special = {self.pad_token_id, self.eos_token_id}
        for row in outputs:
            ids = row.tolist() if hasattr(row, "tolist") else list(row)
            ids = [i for i in ids if i not in special]
            out.append(self.tok.decode(ids, skip_special_tokens=skip_special_tokens).strip())
        return out


@lru_cache(maxsize=1)
def _load(device):
    tok_path = hf_hub_download(repo_id=MODEL_ID, filename="tokenizer.json")
    tokenizer = _Tok(Tokenizer.from_file(tok_path))
    dtype = torch.bfloat16 if str(device).startswith("cuda") else torch.float32
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_ID, torch_dtype=dtype).to(device)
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
