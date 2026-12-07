import pytest

from app.domain.enums import Language, SectionKind
from app.ingestion.chunking import ChunkingConfig, chunk_document, split_sentences
from app.ingestion.types import ExcludedSpan, SectionSpan, Span

CONFIG = ChunkingConfig(window_sentences=3, stride_sentences=2, max_words=90)


def sentences(text: str) -> list[str]:
    return [text[s.start : s.end] for s in split_sentences(text, Span(0, len(text)))]


def test_split_sentences_respects_abbreviations_and_initials() -> None:
    text = (
        "Dkt. Mbwana na wenzake walifanya utafiti. Matokeo yalionekana (uk. 12) wazi. "
        "Smith et al. found a 2.5 increase. J. K. Nyerere aliandika kitabu. Fig. 3 shows it."
    )
    assert sentences(text) == [
        "Dkt. Mbwana na wenzake walifanya utafiti.",
        "Matokeo yalionekana (uk. 12) wazi.",
        "Smith et al. found a 2.5 increase.",
        "J. K. Nyerere aliandika kitabu.",
        "Fig. 3 shows it.",
    ]


def test_paragraph_breaks_always_split() -> None:
    assert sentences("Kichwa cha habari\n\nAya mpya inaanza hapa.") == [
        "Kichwa cha habari",
        "Aya mpya inaanza hapa.",
    ]


def body(text: str) -> list[SectionSpan]:
    return [SectionSpan(SectionKind.BODY, Span(0, len(text)), excluded=False)]


def test_windows_of_three_sentences_with_stride_two() -> None:
    text = " ".join(f"Sentensi ya {n} ina maneno machache." for n in range(1, 6))
    chunks = chunk_document(text, body(text), [], CONFIG, Language.SW)
    assert [c.text.count(".") for c in chunks] == [3, 3]
    assert chunks[0].text.startswith("Sentensi ya 1")
    assert chunks[1].text.startswith("Sentensi ya 3")
    assert chunks[1].text.endswith("ya 5 ina maneno machache.")


def test_offsets_index_the_original_text() -> None:
    text = "Utafiti huu ni muhimu. Unaangalia wakulima.\n\nThis is English. It is short."
    for chunk in chunk_document(text, body(text), [], CONFIG, Language.SW):
        assert text[chunk.span.start : chunk.span.end] == chunk.text


def test_no_chunk_exceeds_max_words() -> None:
    long_sentence = " ".join(["neno"] * 250) + "."
    text = f"Mwanzo mfupi. {long_sentence} Mwisho mfupi."
    chunks = chunk_document(text, body(text), [], CONFIG, Language.SW)
    assert max(len(c.text.split()) for c in chunks) <= CONFIG.max_words
    assert sum(len(c.text.split()) for c in chunks) >= 252


def test_excluded_sections_and_quotes_get_their_own_chunks() -> None:
    intro = "Utafiti huu ni muhimu sana kwa wakulima. "
    quote = "“kilimo ni uti wa mgongo”"
    rest = " (Nyerere, 1967). Hitimisho linafuata hapa."
    refs = "Nyerere, J. (1967). Ujamaa. Dar es Salaam."
    text = intro + quote + rest + "\n\n" + refs
    refs_start = text.index(refs)
    sections = [
        SectionSpan(SectionKind.BODY, Span(0, refs_start), excluded=False),
        SectionSpan(SectionKind.REFERENCES, Span(refs_start, len(text)), excluded=True),
    ]
    q_start = text.index(quote)
    quotes = [ExcludedSpan(Span(q_start, q_start + len(quote)), "quoted_and_cited")]
    chunks = chunk_document(text, sections, quotes, CONFIG, Language.SW)
    excluded = [(c.text, c.exclusion_reason) for c in chunks if c.excluded]
    assert (quote, "quoted_and_cited") in excluded
    assert all(reason == "references" for t, reason in excluded if "Ujamaa" in t)
    assert not any(quote in c.text for c in chunks if not c.excluded)
    assert [c.index for c in chunks] == list(range(len(chunks)))


def test_chunk_language_is_detected_per_chunk() -> None:
    text = "Utafiti huu unachunguza athari za mabadiliko ya tabianchi kwa wakulima wa eneo hili."
    text += "\n\nThe study examines the effect of climate change on the farmers of this region."
    one_sentence = ChunkingConfig(window_sentences=1, stride_sentences=1, max_words=90)
    chunks = chunk_document(text, body(text), [], one_sentence, Language.MIXED)
    assert [c.language for c in chunks] == [Language.SW, Language.EN]
    both = chunk_document(text, body(text), [], CONFIG, Language.SW)
    assert [c.language for c in both] == [Language.MIXED]


@pytest.mark.parametrize(("window", "stride", "words"), [(3, 0, 90), (2, 3, 90), (3, 2, 0)])
def test_invalid_config(window: int, stride: int, words: int) -> None:
    with pytest.raises(ValueError, match="stride"):
        ChunkingConfig(window, stride, words)
