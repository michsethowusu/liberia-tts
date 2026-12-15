import pytest

from unified_tts.text_frontend import normalize_text, prepare_tts_text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I was born on 2nd January, 1990.", "I was born on second January, nineteen ninety."),
        (
            "Dr. Smith paid $5 for 10% of 2 kg of rice.",
            "Doctor Smith paid five dollars for ten percent of two kilograms of rice.",
        ),
        ("The U.S.A. and USA and U.S. met.", "The U S A and U S A and U S met."),
        (
            "It is 5 km away at 2.5 km/h.",
            "It is five kilometers away at two point five kilometers per hour.",
        ),
        ("Please call Mr. Johnson etc. ASAP.", "Please call Mister Johnson et cetera A S A P."),
        ("He said e.g. this is 1,000 units.", "He said for example this is one thousand units."),
        (
            "St. John paid $1.50 and 5 naira.",
            "Saint John paid one dollar and fifty cents and five naira.",
        ),
        ("Hello at 3:05 PM.", "Hello at three o five P M"),
        ("KOG will air at 6 PM.", "K O G will air at six PM."),
        ("COVID-19 is here.", "COVID-19 is here."),
    ],
)
def test_normalize_text(text, expected):
    assert normalize_text(text) == expected


def test_normalize_text_handles_empty_input():
    assert normalize_text("   ") == ""
    assert normalize_text(None) == ""


def test_prepare_tts_text_returns_kyutai_prepared_text():
    prepared = prepare_tts_text("hello there")
    assert prepared.normalized == "hello there"
    assert prepared.text.strip() == "Hello there."
    assert prepared.chunks == [prepared.text]
    assert prepared.frontend == "kyutai_text_v2"


def test_prepare_tts_text_handles_empty_input():
    prepared = prepare_tts_text("   ")
    assert prepared.normalized == ""
    assert prepared.text == ""
    assert prepared.chunks == []
