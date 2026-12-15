import re
from dataclasses import dataclass

KYUTAI_REPLACE_CHARACTERS = {
    "\u2019": "'",
    "\u2018": "'",
    "\u201c": '"',
    "\u201d": '"',
}

_LEXICAL_ABBREVIATIONS = {
    "dr": "Doctor",
    "mr": "Mister",
    "mrs": "Missus",
    "ms": "Miss",
    "prof": "Professor",
    "jr": "Junior",
    "sr": "Senior",
    "etc": "et cetera",
    "vs": "versus",
    "eg": "for example",
    "ie": "that is",
}

_UNITS = {
    "kg": ("kilograms", "kilogram"),
    "km": ("kilometers", "kilometer"),
    "cm": ("centimeters", "centimeter"),
    "mm": ("millimeters", "millimeter"),
    "m": ("meters", "meter"),
    "mg": ("milligrams", "milligram"),
    "g": ("grams", "gram"),
    "l": ("liters", "liter"),
    "ml": ("milliliters", "milliliter"),
    "ft": ("feet", "foot"),
    "in": ("inches", "inch"),
    "lb": ("pounds", "pound"),
    "lbs": ("pounds", "pound"),
    "oz": ("ounces", "ounce"),
    "hr": ("hours", "hour"),
    "hrs": ("hours", "hour"),
    "min": ("minutes", "minute"),
    "mins": ("minutes", "minute"),
    "sec": ("seconds", "second"),
    "secs": ("seconds", "second"),
    "mph": ("miles per hour", "miles per hour"),
    "kph": ("kilometers per hour", "kilometers per hour"),
}

_CURRENCY = {
    "$": ("dollar", "dollars", "cent", "cents"),
    "\u20ac": ("euro", "euros", "cent", "cents"),
    "\u00a3": ("pound", "pounds", "penny", "pence"),
    "\u20a6": ("naira", "naira", "kobo", "kobo"),
}

_RATE_UNITS = {
    "km/h": "kilometers per hour",
    "m/s": "meters per second",
    "kg/h": "kilograms per hour",
    "l/h": "liters per hour",
}

_PROTECTED_CAPS = {
    "A",
    "I",
    "OK",
    "OKAY",
    "YES",
    "NO",
    "THE",
    "AND",
    "BUT",
    "FOR",
    "NOT",
    "YOU",
    "ARE",
    "ALL",
    "CAN",
    "WILL",
    "JUST",
    "HOW",
    "WHAT",
    "WHY",
    "WHO",
    "WHERE",
    "WHEN",
    "THIS",
    "THAT",
    "THESE",
    "THOSE",
    "HAVE",
    "HAS",
    "HAD",
    "ONE",
    "TWO",
    "THREE",
    "FOUR",
    "FIVE",
    "SIX",
    "SEVEN",
    "EIGHT",
    "NINE",
    "TEN",
    "AM",
    "PM",
}

_TERMINAL_PUNCTUATION = ".!?\u2026"
_WEAK_PUNCTUATION = ",;:-\u2013\u2014"

_ORDINAL_RE = re.compile(r"(?<![\w.-])(\d+)(st|nd|rd|th)\b", re.IGNORECASE)
_DECIMAL_RE = re.compile(r"(?<![\w.-])(\d+)\.(\d+)(?![\w.-])")
_NUMBER_RE = re.compile(r"(?<![\w.-])(\d{1,3}(?:,\d{3})+|\d+)\b")
_PERCENT_RE = re.compile(r"(?<![\w.-])(\d+(?:\.\d+)?)\s*%")
_CURRENCY_RE = re.compile(
    r"([$\u20ac\u00a3\u20a6])\s*(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\b"
)
_RATE_UNIT_RE = re.compile(
    r"(?<![\w.-])(\d+(?:\.\d+)?)\s*(km/h|m/s|kg/h|l/h)\b",
    re.IGNORECASE,
)
_UNIT_RE = re.compile(
    r"(?<![\w.-])(\d+(?:\.\d+)?)\s*"
    r"(kg|km|cm|mm|mg|mph|kph|lbs|lb|oz|ft|in|hrs|hr|mins|min|secs|sec|ml|m|g|l)\b",
    re.IGNORECASE,
)
_TIME_RE = re.compile(
    r"(?<![\w.-])(\d{1,2}):(\d{2})(?:\s*([AaPp]\.?[Mm]\.?))?(?!\d)"
)
_ABBREV_RE = re.compile(
    r"(?<![\w.])(Mrs|Mr|Ms|Dr|Prof|Jr|Sr|etc|vs|e\.g|i\.e)\.?(?!\w)",
    re.IGNORECASE,
)
_ST_NAME_RE = re.compile(r"(?<![\w.])St\.\s+([A-Z][\w'-]+)")
_DOTTED_ACRONYM_RE = re.compile(r"(?<![\w.])(?:[A-Za-z]\.){2,}[A-Za-z]?\.?(?!\w)")
_CAPS_ACRONYM_RE = re.compile(r"(?<![\w.-])([A-Z]{2,6})(?![\w-])")


@dataclass
class NormalizedText:
    normalized: str
    text: str
    chunks: list[str]
    frontend: str = "kyutai_text_v2"


def _num2words(value, to="cardinal"):
    from num2words import num2words as convert

    return convert(value, lang="en", to=to).replace("-", " ").replace(",", "")


def _cardinal(value):
    return _num2words(int(value), to="cardinal")


def _ordinal(value):
    return _num2words(int(value), to="ordinal")


def _year(value):
    try:
        return _num2words(int(value), to="year")
    except Exception:
        return _cardinal(value)


def _decimal_words(whole, fraction):
    fraction_words = " ".join(_cardinal(int(digit)) for digit in fraction)
    return f"{_cardinal(int(whole))} point {fraction_words}"


def _normalize_decimal(match):
    return _decimal_words(match.group(1), match.group(2))


def _normalize_currency(match):
    symbol, amount = match.group(1), match.group(2).replace(",", "")
    singular, plural, cent_singular, cent_plural = _CURRENCY[symbol]
    if "." not in amount:
        value = int(amount)
        return f"{_cardinal(value)} {singular if value == 1 else plural}"
    whole_text, fraction_text = amount.split(".", 1)
    whole = int(whole_text)
    cents = int((fraction_text + "00")[:2])
    words = [f"{_cardinal(whole)} {singular if whole == 1 else plural}"]
    if cents:
        words.extend(["and", f"{_cardinal(cents)} {cent_singular if cents == 1 else cent_plural}"])
    return " ".join(words)


def _normalize_percent(match):
    value = match.group(1)
    if "." in value:
        whole, fraction = value.split(".", 1)
        words = _decimal_words(whole, fraction)
    else:
        words = _cardinal(int(value))
    return f"{words} percent"


def _normalize_ordinal(match):
    return _ordinal(int(match.group(1)))


def _normalize_rate_unit(match):
    value = match.group(1)
    unit = match.group(2).lower()
    if "." in value:
        whole, fraction = value.split(".", 1)
        quantity = _decimal_words(whole, fraction)
    else:
        quantity = _cardinal(int(value))
    return f"{quantity} {_RATE_UNITS[unit]}"


def _normalize_unit(match):
    value = match.group(1)
    unit = match.group(2).lower()
    if "." in value:
        whole, fraction = value.split(".", 1)
        quantity = _decimal_words(whole, fraction)
        number = float(value)
    else:
        number = int(value)
        quantity = _cardinal(number)
    plural, singular = _UNITS[unit]
    name = singular if number == 1 else plural
    return f"{quantity} {name}"


def _normalize_time(match):
    hour = int(match.group(1))
    minute = int(match.group(2))
    suffix = (match.group(3) or "").replace(".", "").upper()
    if minute == 0:
        minute_words = "o clock"
    elif minute < 10:
        minute_words = f"o {_cardinal(minute)}"
    else:
        minute_words = _cardinal(minute)
    words = [_cardinal(hour), minute_words]
    if suffix == "AM":
        words.append("A M")
    elif suffix == "PM":
        words.append("P M")
    return " ".join(words)


def _expand_abbreviation(match):
    raw = match.group(1)
    replacement = _LEXICAL_ABBREVIATIONS.get(raw.lower().replace(".", ""))
    if replacement is None:
        return match.group(0)
    if raw.isupper() and len(raw) <= 4:
        return replacement.upper()
    if raw[:1].isupper():
        return replacement
    return replacement.lower()


def _expand_saint(match):
    return f"Saint {match.group(1)}"


def _expand_dotted_acronym(match):
    return " ".join(letter.upper() for letter in re.findall(r"[A-Za-z]", match.group(0)))


def _expand_caps_acronym(match):
    token = match.group(1)
    if token in _PROTECTED_CAPS:
        return token
    return " ".join(token)


def normalize_text(text):
    if text is None:
        return ""
    output = str(text).strip()
    if not output:
        return ""
    output = output.translate(str.maketrans(KYUTAI_REPLACE_CHARACTERS))
    output = re.sub(r"\s+", " ", output)

    output = _CURRENCY_RE.sub(_normalize_currency, output)
    output = _PERCENT_RE.sub(_normalize_percent, output)
    output = _TIME_RE.sub(_normalize_time, output)
    output = _RATE_UNIT_RE.sub(_normalize_rate_unit, output)
    output = _UNIT_RE.sub(_normalize_unit, output)
    output = _ORDINAL_RE.sub(_normalize_ordinal, output)
    output = _DECIMAL_RE.sub(_normalize_decimal, output)
    output = _ABBREV_RE.sub(_expand_abbreviation, output)
    output = _ST_NAME_RE.sub(_expand_saint, output)
    output = _DOTTED_ACRONYM_RE.sub(_expand_dotted_acronym, output)
    output = _CAPS_ACRONYM_RE.sub(_expand_caps_acronym, output)

    def replace_number(match):
        token = match.group(1)
        digits = token.replace(",", "")
        if len(digits) == 4 and digits.startswith(("19", "20")):
            return _year(digits)
        return _cardinal(int(digits))

    output = _NUMBER_RE.sub(replace_number, output)
    return re.sub(r"\s+", " ", output).strip()


def _fallback_prepare(text):
    prepared = re.sub(r"\s+", " ", text.replace("\n", " ").replace("\r", " ")).strip()
    if not prepared:
        raise ValueError("Text prompt cannot be empty")
    if not prepared[0].isupper():
        prepared = prepared[0].upper() + prepared[1:]
    core = prepared.rstrip(_TERMINAL_PUNCTUATION + " ")
    closers = prepared[len(core):].strip()
    if not core or core[-1] not in _TERMINAL_PUNCTUATION:
        if core and core[-1] in _WEAK_PUNCTUATION:
            core = core.rstrip(_WEAK_PUNCTUATION + " ")
        prepared = f"{core}.{closers}"
    frames_guess = 3 if len(prepared.split()) <= 4 else 1
    if len(prepared.split()) < 5:
        prepared = " " * 8 + prepared
    return prepared, frames_guess


def prepare_tts_text(text, tokenizer=None, max_tokens=50):
    normalized = normalize_text(text)
    if not normalized:
        return NormalizedText(normalized="", text="", chunks=[])

    try:
        from pocket_tts.models.text_chunking import (
            prepare_text_prompt,
            split_into_best_sentences,
        )
    except ImportError:
        prepared, _ = _fallback_prepare(normalized)
        return NormalizedText(normalized=normalized, text=prepared, chunks=[prepared])

    kwargs = {
        "pad_with_spaces_for_short_inputs": True,
        "remove_semicolons": False,
        "append_terminal_punctuation": True,
        "capitalize_first_letter": True,
        "replace_characters": KYUTAI_REPLACE_CHARACTERS,
    }
    if tokenizer is not None:
        chunks = split_into_best_sentences(
            tokenizer,
            normalized,
            max_tokens=max_tokens,
            **kwargs,
        )
    else:
        prepared, _ = prepare_text_prompt(normalized, **kwargs)
        chunks = [prepared]
    return NormalizedText(
        normalized=normalized,
        text=" ".join(chunks),
        chunks=chunks,
    )
