import io
import zipfile

import pytest

from app.domain.enums import MimeType
from app.ingestion.extract import (
    PARAGRAPH_SEPARATOR,
    ExtractionError,
    ExtractionLimits,
    assemble,
    clean_block,
    extract,
    remove_page_furniture,
)
from tests.unit.ingestion.builders import LIMITS, make_docx, make_pdf

BODY_SW = (
    "Utafiti huu unachunguza athari za mabadiliko ya tabianchi kwa wakulima wadogo "
    "katika mikoa ya kati ya Tanzania."
)
BODY_EN = (
    "This study examines how small farmers in central Tanzania adapt to changing rainfall patterns."
)


def test_clean_block_joins_hyphenated_line_breaks_and_whitespace() -> None:
    assert clean_block("maba-\ndiliko  ya\n tabianchi­") == "mabadiliko ya tabianchi"


def test_clean_block_normalises_to_nfc() -> None:
    assert clean_block("é") == "é"


def test_assemble_offsets_index_the_text() -> None:
    result = assemble([("Kwanza", 1, False), ("", 1, False), ("Pili", 2, True)], page_count=2)
    assert result.text == f"Kwanza{PARAGRAPH_SEPARATOR}Pili"
    for paragraph, expected in zip(result.paragraphs, ["Kwanza", "Pili"], strict=True):
        assert result.text[paragraph.span.start : paragraph.span.end] == expected
    assert result.paragraphs[1].is_heading


def test_assemble_rejects_empty_documents() -> None:
    with pytest.raises(ExtractionError):
        assemble([("", None, False)], page_count=None)


def test_remove_page_furniture_drops_numbers_and_running_headers() -> None:
    pages = [[f"Sura ya 2 ukurasa {n}", BODY_SW + str(n), str(n)] for n in range(1, 5)]
    cleaned = remove_page_furniture(pages)
    assert cleaned == [[BODY_SW + str(n)] for n in range(1, 5)]


def test_extract_pdf_text_and_pages() -> None:
    data = make_pdf([[BODY_SW], [BODY_EN]])
    result = extract(data, MimeType.PDF, LIMITS, ocr=None)
    assert BODY_SW in result.text
    assert BODY_EN in result.text
    assert result.page_count == 2
    assert [p.page for p in result.paragraphs] == [1, 2]
    assert result.ocr_pages == ()


def test_extract_pdf_sends_empty_pages_to_ocr() -> None:
    calls: list[bytes] = []

    def fake_ocr(png: bytes) -> str:
        calls.append(png)
        return "Maandishi yaliyosomwa kwa OCR kutoka ukurasa uliochanganuliwa."

    result = extract(make_pdf([[BODY_SW], []]), MimeType.PDF, LIMITS, ocr=fake_ocr)
    assert len(calls) == 1
    assert calls[0].startswith(b"\x89PNG")
    assert result.ocr_pages == (2,)
    assert "OCR kutoka ukurasa" in result.text


def test_extract_pdf_page_limit() -> None:
    limits = ExtractionLimits(1, 20, 72, 1024)
    with pytest.raises(ExtractionError, match="limit is 1"):
        extract(make_pdf([[BODY_SW], [BODY_EN]]), MimeType.PDF, limits, ocr=None)


def test_extract_rejects_damaged_pdf() -> None:
    with pytest.raises(ExtractionError):
        extract(b"%PDF-1.7 garbage", MimeType.PDF, LIMITS, ocr=None)


def test_extract_docx_paragraphs_headings_and_tables() -> None:
    data = make_docx(
        [("Heading 1", "SURA YA KWANZA"), ("Normal", BODY_SW)],
        table=[["Mkoa", "Wakulima"], ["Dodoma", "120"]],
    )
    result = extract(data, MimeType.DOCX, LIMITS, ocr=None)
    texts = [result.text[p.span.start : p.span.end] for p in result.paragraphs]
    assert texts == ["SURA YA KWANZA", BODY_SW, "Mkoa | Wakulima", "Dodoma | 120"]
    assert [p.is_heading for p in result.paragraphs] == [True, False, False, False]
    assert result.page_count is None


def test_extract_docx_rejects_zip_without_word_document() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("hello.txt", "habari")
    with pytest.raises(ExtractionError, match="not a Word document"):
        extract(buffer.getvalue(), MimeType.DOCX, LIMITS, ocr=None)


def test_extract_docx_rejects_zip_bombs() -> None:
    limits = ExtractionLimits(10, 20, 72, max_docx_uncompressed_bytes=1000)
    with pytest.raises(ExtractionError, match="too large"):
        extract(make_docx([("Normal", BODY_SW)]), MimeType.DOCX, limits, ocr=None)


def test_remove_page_furniture_keeps_long_repeated_paragraphs() -> None:
    # A long paragraph is body text even if it repeats, e.g. a recurring table note.
    pages = [[BODY_SW, f"{BODY_EN} {n}"] for n in range(4)]
    assert remove_page_furniture(pages) == pages
