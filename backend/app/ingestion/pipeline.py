"""Ingestion pipeline: file bytes -> text, language, sections and chunks. No database access."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.enums import Language, MimeType
from app.ingestion.chunking import ChunkingConfig, chunk_document
from app.ingestion.extract import ExtractionLimits, OcrFunc, extract
from app.ingestion.language import combine, detect_text, words
from app.ingestion.structure import find_cited_quotes, find_sections
from app.ingestion.types import ChunkSpan, ExcludedSpan, ExtractedText, SectionSpan

# Chunks need a language even when detection finds no evidence (e.g. a page of numbers).
FALLBACK_LANGUAGE = Language.MIXED


@dataclass(frozen=True)
class IngestionResult:
    extracted: ExtractedText
    language: Language | None  # whole document; None if nothing could be detected
    sections: tuple[SectionSpan, ...]
    quotes: tuple[ExcludedSpan, ...]
    chunks: tuple[ChunkSpan, ...]


def ingest(
    data: bytes,
    mime: MimeType,
    limits: ExtractionLimits,
    chunking: ChunkingConfig,
    ocr: OcrFunc | None,
) -> IngestionResult:
    extracted = extract(data, mime, limits, ocr)
    sections = find_sections(extracted)
    quotes = find_cited_quotes(extracted.text, sections)
    language = document_language(extracted, sections)
    chunks = chunk_document(
        extracted.text, sections, quotes, chunking, language or FALLBACK_LANGUAGE
    )
    return IngestionResult(extracted, language, tuple(sections), tuple(quotes), tuple(chunks))


def document_language(extracted: ExtractedText, sections: list[SectionSpan]) -> Language | None:
    """Language of the included text, weighted by paragraph length."""
    included = [s.span for s in sections if not s.excluded]
    counts = {Language.EN: 0, Language.SW: 0}
    for paragraph in extracted.paragraphs:
        if not any(paragraph.span.overlaps(span) for span in included):
            continue
        text = extracted.text[paragraph.span.start : paragraph.span.end]
        language = detect_text(text)
        size = len(words(text))
        if language is Language.MIXED:
            counts[Language.EN] += size // 2
            counts[Language.SW] += size - size // 2
        elif language is not None:
            counts[language] += size
    return combine(counts.items(), default=None)
