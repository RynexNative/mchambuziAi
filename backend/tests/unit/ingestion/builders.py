"""Build small synthetic PDF and DOCX files in memory. No real theses, ever."""

from __future__ import annotations

import io
from collections.abc import Sequence

from app.ingestion.extract import ExtractionLimits

LIMITS = ExtractionLimits(
    max_pages=20, ocr_min_chars=20, ocr_dpi=72, max_docx_uncompressed_bytes=5 * 1024 * 1024
)


def make_pdf(pages: Sequence[Sequence[str]]) -> bytes:
    """One list of paragraphs per page; an empty list makes a blank (scan-like) page."""
    import pymupdf

    doc = pymupdf.open()
    for paragraphs in pages:
        page = doc.new_page()
        y = 72.0
        for paragraph in paragraphs:
            rect = pymupdf.Rect(72, y, 520, y + 120)
            page.insert_textbox(rect, paragraph, fontsize=10)
            y += 130
    data: bytes = doc.tobytes()
    doc.close()
    return data


def make_docx(blocks: Sequence[tuple[str, str]], table: Sequence[Sequence[str]] = ()) -> bytes:
    """(style, text) pairs, e.g. ("Heading 1", "SURA YA KWANZA") or ("Normal", "...")."""
    import docx

    document = docx.Document()
    for style, text in blocks:
        document.add_paragraph(text, style=style)
    if table:
        grid = document.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, value in enumerate(row):
                grid.cell(r, c).text = value
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


PROSE_SW = (
    "Sura hii inaeleza historia ya kilimo katika eneo la utafiti na changamoto ambazo "
    "wakulima wadogo wamekuwa wakikabiliana nazo kwa miaka mingi iliyopita."
)
PROSE_EN = (
    "This chapter describes the history of farming in the study area and the challenges "
    "that small farmers have faced over many years."
)


def thesis_paragraphs() -> list[tuple[str, int | None, bool]]:
    """A tiny synthetic thesis: title page, TOC, abstract, chapter, references, appendix."""
    return [
        ("CHUO KIKUU CHA MFANO", 1, False),
        ("Tasnifu ya Uzamili kuhusu Kilimo", 1, False),
        ("YALIYOMO", 2, False),
        ("Ikisiri ........ iv", 2, False),
        ("Sura ya Kwanza ........ 1", 2, False),
        ("Marejeleo ........ 40", 2, False),
        ("IKISIRI", 3, False),
        (PROSE_SW, 3, False),
        ("SURA YA KWANZA", 4, False),
        (PROSE_SW, 4, False),
        (PROSE_EN, 4, False),
        ("MAREJELEO", 5, False),
        ("Mbwana, J. (2019). Kilimo na Tabianchi. Dar es Salaam: TUKI.", 5, False),
        ("KIAMBATISHO A", 6, False),
        ("Dodoso la wakulima lilikuwa na maswali kumi na mawili kuhusu mazao yao.", 6, False),
    ]
