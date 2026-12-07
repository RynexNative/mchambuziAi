"""Text extraction from PDF (PyMuPDF, OCR fallback) and DOCX (python-docx)."""

from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from app.domain.enums import MimeType
from app.ingestion.types import ExtractedText, Paragraph, Span

# Takes a PNG image of one page, returns its text.
OcrFunc = Callable[[bytes], str]

PARAGRAPH_SEPARATOR = "\n\n"
_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")
_WHITESPACE = re.compile(r"\s+")
_PAGE_NUMBER = re.compile(r"^(?:page\s+|ukurasa\s+)?(?:\d{1,4}|[ivxlcdm]{1,8})$", re.IGNORECASE)
_DIGITS = re.compile(r"\d+")
EDGE_LINES = 2  # running headers/footers sit in the first or last two blocks of a page
MAX_FURNITURE_WORDS = 10


class ExtractionError(ValueError):
    """The file cannot be read safely. The message is safe to show to the user."""


@dataclass(frozen=True)
class ExtractionLimits:
    max_pages: int
    ocr_min_chars: int  # a PDF page with fewer extracted characters is sent to OCR
    ocr_dpi: int
    max_docx_uncompressed_bytes: int


def extract(
    data: bytes, mime: MimeType, limits: ExtractionLimits, ocr: OcrFunc | None
) -> ExtractedText:
    if mime is MimeType.PDF:
        return extract_pdf(data, limits, ocr)
    return extract_docx(data, limits)


# --- PDF -------------------------------------------------------------------------------------


def extract_pdf(data: bytes, limits: ExtractionLimits, ocr: OcrFunc | None) -> ExtractedText:
    import pymupdf

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ExtractionError("The PDF file is damaged or not a PDF.") from exc
    with doc:
        if doc.needs_pass:
            raise ExtractionError("The PDF is password-protected.")
        if doc.page_count > limits.max_pages:
            raise ExtractionError(
                f"The PDF has {doc.page_count} pages; the limit is {limits.max_pages}."
            )
        pages: list[list[str]] = []
        ocr_pages: list[int] = []
        for number, page in enumerate(doc, start=1):
            blocks = [clean_block(b[4]) for b in page.get_text("blocks", sort=True) if b[6] == 0]
            paragraphs = [b for b in blocks if b]
            if sum(len(p) for p in paragraphs) < limits.ocr_min_chars and ocr is not None:
                image = page.get_pixmap(dpi=limits.ocr_dpi).tobytes("png")
                paragraphs = split_paragraphs(ocr(image))
                ocr_pages.append(number)
            pages.append(paragraphs)
        page_count = doc.page_count
    pages = remove_page_furniture(pages)
    return assemble(
        ((text, number, False) for number, page in enumerate(pages, 1) for text in page),
        page_count=page_count,
        ocr_pages=tuple(ocr_pages),
    )


def remove_page_furniture(pages: Sequence[list[str]]) -> list[list[str]]:
    """Drop page numbers and short running headers/footers that repeat on many pages."""
    repeated = _repeated_edge_lines(pages)
    return [
        [
            p
            for i, p in enumerate(page)
            if not _PAGE_NUMBER.match(p) and not (_is_edge(i, page) and _edge_key(p) in repeated)
        ]
        for page in pages
    ]


def _is_edge(index: int, page: Sequence[str]) -> bool:
    near_edge = index < EDGE_LINES or index >= len(page) - EDGE_LINES
    return near_edge and len(page[index].split()) <= MAX_FURNITURE_WORDS


def _repeated_edge_lines(pages: Sequence[list[str]]) -> set[str]:
    if len(pages) < 3:
        return set()
    counts: Counter[str] = Counter()
    for page in pages:
        counts.update({_edge_key(p) for i, p in enumerate(page) if _is_edge(i, page)})
    return {key for key, n in counts.items() if n >= max(3, len(pages) // 2)}


def _edge_key(paragraph: str) -> str:
    # "Chapter 2 ... page 14" and "... page 15" are the same running header.
    return _DIGITS.sub("#", paragraph.lower())


# --- DOCX ------------------------------------------------------------------------------------


def extract_docx(data: bytes, limits: ExtractionLimits) -> ExtractedText:
    import docx
    from docx.table import Table

    _check_docx_archive(data, limits.max_docx_uncompressed_bytes)
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:
        raise ExtractionError("The DOCX file is damaged or not a Word document.") from exc
    items: list[tuple[str, int | None, bool]] = []
    for block in document.iter_inner_content():
        if isinstance(block, Table):
            items.extend((text, None, False) for text in _table_rows(block))
        else:
            style = (block.style.name if block.style is not None else "") or ""
            heading = style.startswith("Heading") or style == "Title"
            items.append((clean_block(block.text), None, heading))
    return assemble(items, page_count=None)


def _table_rows(table: object) -> list[str]:
    rows = []
    for row in table.rows:  # type: ignore[attr-defined]
        cells = [clean_block(cell.text) for cell in row.cells]
        rows.append(" | ".join(dict.fromkeys(c for c in cells if c)))  # merged cells repeat
    return rows


def _check_docx_archive(data: bytes, max_uncompressed: int) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
            total = sum(info.file_size for info in archive.infolist())
    except zipfile.BadZipFile as exc:
        raise ExtractionError("The DOCX file is damaged or not a Word document.") from exc
    if "word/document.xml" not in names:
        raise ExtractionError("The file is not a Word document.")
    if total > max_uncompressed:
        raise ExtractionError("The DOCX file is too large once unpacked.")


# --- shared ----------------------------------------------------------------------------------


def clean_block(raw: str) -> str:
    """Normalise one paragraph: NFC, re-join hyphenated line breaks, collapse whitespace."""
    text = unicodedata.normalize("NFC", raw).replace("­", "")  # soft hyphen
    text = _HYPHEN_BREAK.sub(r"\1\2", text)
    return _WHITESPACE.sub(" ", text).strip()


def split_paragraphs(text: str) -> list[str]:
    """Split OCR output on blank lines."""
    return [p for p in (clean_block(b) for b in re.split(r"\n\s*\n", text)) if p]


def assemble(
    items: Iterable[tuple[str, int | None, bool]],
    page_count: int | None,
    ocr_pages: tuple[int, ...] = (),
) -> ExtractedText:
    """Join paragraphs into one text and record each paragraph's offsets."""
    parts: list[str] = []
    paragraphs: list[Paragraph] = []
    position = 0
    for text, page, heading in items:
        if not text:
            continue
        if parts:
            position += len(PARAGRAPH_SEPARATOR)
        paragraphs.append(Paragraph(Span(position, position + len(text)), page, heading))
        parts.append(text)
        position += len(text)
    if not parts:
        raise ExtractionError("No text could be extracted from the file.")
    return ExtractedText(
        text=PARAGRAPH_SEPARATOR.join(parts),
        paragraphs=tuple(paragraphs),
        page_count=page_count,
        ocr_pages=ocr_pages,
    )
