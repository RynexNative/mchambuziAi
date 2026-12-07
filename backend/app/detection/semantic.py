"""Paraphrase and translation matching on sentence embeddings (ADR 0005).

Units are sentences, not chunks: a chunk embedding dilutes one translated sentence among the
student's own sentences until it no longer matches (measured in
`eval/experiments/semantic_granularity.md`). Pure functions; the worker embeds and searches.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.detection.merge import Candidate
from app.domain.enums import Language, MatchType
from app.ingestion.chunking import split_long, split_sentences
from app.ingestion.language import detect_text
from app.ingestion.types import Span


@dataclass(frozen=True)
class SemanticUnit:
    chunk_id: uuid.UUID  # first chunk that contains the sentence
    start: int  # offsets in the document's text
    end: int
    text: str
    language: Language


@dataclass(frozen=True)
class Neighbour:
    """A repository sentence close to a suspect sentence."""

    document_id: uuid.UUID
    start: int
    end: int
    language: Language
    similarity: float  # cosine, 0..1


def semantic_units(
    text: str,
    chunks: Sequence[tuple[uuid.UUID, int, int]],
    *,
    max_words: int,
    min_words: int,
    default_language: Language,
) -> list[SemanticUnit]:
    """Sentences of the given (counted) chunks, each once, in document order.

    Chunks overlap, so a sentence usually appears in two of them. Sentences longer than
    `max_words` are split so they fit the embedding model; shorter than `min_words` are
    skipped (headings, table labels, "Jedwali 4.2").
    """
    seen: set[tuple[int, int]] = set()
    units: list[SemanticUnit] = []
    for chunk_id, start, end in sorted(chunks, key=lambda c: c[1]):
        for sentence in split_sentences(text, Span(start, end)):
            for piece in split_long(text, sentence, max_words):
                key = (piece.start, piece.end)
                piece_text = text[piece.start : piece.end]
                if key in seen or len(piece_text.split()) < min_words:
                    continue
                seen.add(key)
                language = detect_text(piece_text, default=default_language) or default_language
                units.append(SemanticUnit(chunk_id, piece.start, piece.end, piece_text, language))
    return sorted(units, key=lambda u: u.start)


def match_type(suspect: Language, source: Language) -> MatchType:
    """Different clear languages make a translation; anything else is a paraphrase."""
    clear = {Language.EN, Language.SW}
    if suspect in clear and source in clear and suspect is not source:
        return MatchType.TRANSLATION
    return MatchType.PARAPHRASE


def semantic_candidates(
    units: Sequence[SemanticUnit],
    neighbours: Sequence[Sequence[Neighbour]],
    threshold: float,
    exact_spans: Mapping[str, Sequence[tuple[int, int]]],
) -> list[Candidate]:
    """Best neighbour per suspect sentence and source document, at or above the threshold.

    A sentence already covered by an exact match from the same source is left out: the exact
    match is the stronger evidence and the report should not count those words twice.
    """
    candidates: list[Candidate] = []
    for unit, found in zip(units, neighbours, strict=True):
        best: dict[uuid.UUID, Neighbour] = {}
        for neighbour in found:
            if neighbour.similarity < threshold:
                continue
            current = best.get(neighbour.document_id)
            if current is None or neighbour.similarity > current.similarity:
                best[neighbour.document_id] = neighbour
        for document_id, neighbour in best.items():
            source_id = str(document_id)
            if any(
                start < unit.end and unit.start < end
                for start, end in exact_spans.get(source_id, ())
            ):
                continue
            candidates.append(
                Candidate(
                    chunk_id=unit.chunk_id,
                    start=unit.start,
                    end=unit.end,
                    source_id=source_id,
                    source_start=neighbour.start,
                    source_end=neighbour.end,
                    match_type=match_type(unit.language, neighbour.language),
                    similarity=round(min(max(neighbour.similarity, 0.0), 1.0), 4),
                )
            )
    return candidates
