import pytest

from app.domain.enums import Language
from app.ingestion.language import combine, detect_sentence, detect_text, words

EN = "The study examines the effect of climate change on farmers in the region."
SW = "Utafiti huu unachunguza athari za mabadiliko ya tabianchi kwa wakulima wa eneo hili."


def test_words_lowercases_and_keeps_apostrophes() -> None:
    assert words("Farmers' NG'OMBE wa 2024") == ["farmers", "ng'ombe", "wa"]


@pytest.mark.parametrize(("text", "expected"), [(EN, Language.EN), (SW, Language.SW)])
def test_detect_sentence(text: str, expected: Language) -> None:
    assert detect_sentence(text) is expected


def test_too_short_sentence_has_no_language() -> None:
    assert detect_sentence("Jedwali 4") is None


def test_vowel_endings_decide_without_function_words() -> None:
    assert detect_sentence("Wakulima wengine walilima mahindi mengi sana mwaka jana") is Language.SW


def test_mixed_paragraph() -> None:
    assert detect_text(f"{EN} {SW}") is Language.MIXED


def test_default_when_nothing_detected() -> None:
    assert detect_text("12 34", default=Language.MIXED) is Language.MIXED
    assert detect_text("12 34") is None


def test_small_minority_does_not_make_text_mixed() -> None:
    assert combine([(Language.EN, 95), (Language.SW, 5)], None) is Language.EN
