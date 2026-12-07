"""Sentence splitting and sliding-window chunking with exact character offsets."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from app.domain.enums import Language
from app.ingestion.language import detect_text
from app.ingestion.structure import exclusion_reason
from app.ingestion.types import ChunkSpan, ExcludedSpan, SectionSpan, Span

# English and Kiswahili abbreviations that end with "." but do not end a sentence.
ABBREVIATIONS = frozenset(
    """
    e.g i.e et al etc cf vs fig figs no nos vol vols pp p ed eds dr prof mr mrs ms st approx ca
    jan feb mar apr jun jul aug sep sept oct nov dec n.k k.m k.v dkt bw bi mh taz uk mf yaani
    """.split()
)
_BOUNDARY = re.compile(r"[.!?]+[\"'”’)\]]*(?=\s+[\"'“‘(\[]?[A-Z0-9À-Ý])")
_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")
_WORD = re.compile(r"\S+")
_TOKEN_BEFORE_DOT = re.compile(r"([\w.]+)\.*$")


@dataclass(frozen=True)
class ChunkingConfig:
    window_sentences: int
    stride_sentences: int
    max_words: int  # keeps every chunk inside the embedding model's input limit (ADR 0003)

    def __post_init__(self) -> None:
        if not 0 < self.stride_sentences <= self.window_sentences or self.max_words < 1:
            raise ValueError("need 0 < stride <= window and max_words >= 1")


@dataclass(frozen=True)
class _Segment:
    span: Span
    excluded: bool
    reason: str | None


def split_sentences(text: str, span: Span) -> list[Span]:
    """Sentence spans inside `span`, trimmed of whitespace. Paragraph breaks always split."""
    sentences: list[Span] = []
    for block in _blocks(text, span):
        start = block.start
        for match in _BOUNDARY.finditer(text, block.start, block.end):
            if _is_abbreviation(text[block.start : match.start() + 1]):
                continue
            sentences.extend(_trimmed(text, start, match.end()))
            start = match.end()
        sentences.extend(_trimmed(text, start, block.end))
    return sentences


def chunk_document(
    text: str,
    sections: Sequence[SectionSpan],
    quotes: Sequence[ExcludedSpan],
    config: ChunkingConfig,
    document_language: Language,
) -> list[ChunkSpan]:
    """Chunk every section. Excluded text gets its own chunks so the viewer can still show it."""
    chunks: list[ChunkSpan] = []
    for segment in _segments(sections, quotes):
        for span in _windows(split_sentences(text, segment.span), text, config):
            chunk_text = text[span.start : span.end]
            chunks.append(
                ChunkSpan(
                    index=len(chunks),
                    span=span,
                    text=chunk_text,
                    language=detect_text(chunk_text, default=document_language)
                    or document_language,
                    excluded=segment.excluded,
                    exclusion_reason=segment.reason,
                )
            )
    return chunks


def _segments(
    sections: Sequence[SectionSpan], quotes: Sequence[ExcludedSpan]
) -> Iterator[_Segment]:
    """Sections in order, with cited quotations cut out of included sections."""
    for section in sections:
        if section.excluded:
            yield _Segment(section.span, True, exclusion_reason(section))
            continue
        position = section.span.start
        inside = [q for q in quotes if q.span.overlaps(section.span)]
        for quote in sorted(inside, key=lambda q: q.span.start):
            start, end = max(quote.span.start, position), min(quote.span.end, section.span.end)
            if start > position:
                yield _Segment(Span(position, start), False, None)
            yield _Segment(Span(start, end), True, quote.reason)
            position = end
        if position < section.span.end:
            yield _Segment(Span(position, section.span.end), False, None)


def _windows(sentences: Sequence[Span], text: str, config: ChunkingConfig) -> Iterator[Span]:
    """Sliding windows of whole sentences, shrunk or split so none exceeds max_words."""
    units = [piece for s in sentences for piece in split_long(text, s, config.max_words)]
    i = 0
    while i < len(units):
        size = 1
        while (
            size < config.window_sentences
            and i + size < len(units)
            and _word_count(text, units[i].start, units[i + size].end) <= config.max_words
        ):
            size += 1
        yield Span(units[i].start, units[i + size - 1].end)
        if i + size >= len(units):
            return
        i += min(config.stride_sentences, size)


def split_long(text: str, sentence: Span, max_words: int) -> list[Span]:
    """The sentence, or word-split pieces of it when it has more than `max_words` words."""
    words = list(_WORD.finditer(text, sentence.start, sentence.end))
    if len(words) <= max_words:
        return [sentence]
    return [
        Span(words[k].start(), words[min(k + max_words, len(words)) - 1].end())
        for k in range(0, len(words), max_words)
    ]


def _blocks(text: str, span: Span) -> Iterator[Span]:
    start = span.start
    for match in _PARAGRAPH_BREAK.finditer(text, span.start, span.end):
        yield Span(start, match.start())
        start = match.end()
    yield Span(start, span.end)


def _is_abbreviation(before_and_dot: str) -> bool:
    match = _TOKEN_BEFORE_DOT.search(before_and_dot.rstrip(".!?\"'”’)]"))
    if match is None:
        return False
    token = match.group(1).lower().rstrip(".")
    return token in ABBREVIATIONS or (len(token) == 1 and token.isalpha())  # initials: "J. Mbwana"


def _trimmed(text: str, start: int, end: int) -> list[Span]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return [Span(start, end)] if end > start else []


def _word_count(text: str, start: int, end: int) -> int:
    return len(text[start:end].split())
