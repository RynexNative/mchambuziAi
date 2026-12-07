"""Values passed between ingestion stages. Offsets always index `ExtractedText.text`."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import Language, SectionKind


@dataclass(frozen=True)
class Span:
    start: int
    end: int

    def __post_init__(self) -> None:
        if not 0 <= self.start <= self.end:
            raise ValueError(f"invalid span {self.start}..{self.end}")

    def overlaps(self, other: Span) -> bool:
        return self.start < other.end and other.start < self.end


@dataclass(frozen=True)
class Paragraph:
    span: Span
    page: int | None  # 1-based; None for DOCX (no page layout)
    is_heading: bool = False  # from DOCX heading styles; PDF headings are found by text rules


@dataclass(frozen=True)
class ExtractedText:
    text: str  # paragraphs joined by "\n\n"
    paragraphs: tuple[Paragraph, ...]
    page_count: int | None
    ocr_pages: tuple[int, ...] = ()  # 1-based pages whose text came from OCR


@dataclass(frozen=True)
class SectionSpan:
    kind: SectionKind
    span: Span
    excluded: bool


@dataclass(frozen=True)
class ExcludedSpan:
    """Text inside an included section that must still not count, e.g. a cited quotation."""

    span: Span
    reason: str


@dataclass(frozen=True)
class ChunkSpan:
    index: int
    span: Span
    text: str
    language: Language
    excluded: bool
    exclusion_reason: str | None
