from app.domain.enums import Language, MimeType, SectionKind
from app.ingestion.chunking import ChunkingConfig
from app.ingestion.pipeline import ingest
from tests.unit.ingestion.builders import LIMITS, PROSE_EN, make_docx, thesis_paragraphs

CONFIG = ChunkingConfig(window_sentences=3, stride_sentences=2, max_words=90)


def test_docx_end_to_end() -> None:
    blocks = [("Normal", t) for t, _page, _heading in thesis_paragraphs() if t != PROSE_EN]
    result = ingest(make_docx(blocks), MimeType.DOCX, LIMITS, CONFIG, ocr=None)

    assert result.language is Language.SW
    kinds = [s.kind for s in result.sections]
    assert SectionKind.REFERENCES in kinds
    assert SectionKind.BODY in kinds
    text = result.extracted.text
    for chunk in result.chunks:
        assert text[chunk.span.start : chunk.span.end] == chunk.text
    references = [c for c in result.chunks if c.exclusion_reason == "references"]
    assert references
    assert all(c.excluded for c in references)
    assert any(not c.excluded for c in result.chunks)


def test_english_paragraph_in_kiswahili_thesis_makes_it_mixed() -> None:
    blocks = [("Normal", t) for t, _page, _heading in thesis_paragraphs()]
    result = ingest(make_docx(blocks), MimeType.DOCX, LIMITS, CONFIG, ocr=None)
    assert result.language is Language.MIXED
