"""Matching against works found in external sources (pure functions).

External works are compared with the same methods as repository documents, but in memory:
nothing from them is stored in the repository indexes.

- Exact: each work's text is one `SourceChunk`, compared with winnowed fingerprints (ADR 0004).
- Semantic: each work's text is split into sentences; the suspect sentences' vectors are
  compared with them by cosine similarity (ADR 0005).

Every work gets a stable UUID (uuid5 of its source and reference), so the shared candidate,
merge and match code can treat it like a document.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from app.detection.exact import ExactMatch, SourceChunk, SuspectChunk, find_exact_matches
from app.detection.fingerprint import FingerprintConfig, fingerprints
from app.detection.semantic import Neighbour
from app.domain.enums import Language
from app.ingestion.chunking import split_long, split_sentences
from app.ingestion.language import detect_text
from app.ingestion.types import Span
from app.sources.base import SourceRecord

# Namespace for ids of external works. Fixed: changing it changes every stored id.
NAMESPACE = uuid.UUID("6f1c2a0e-6c55-4b8e-9d0e-0b6c8a1d2e3f")


def record_id(record: SourceRecord) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{record.source_type.value}:{record.ref}")


@dataclass(frozen=True)
class RecordUnit:
    record: uuid.UUID
    start: int
    end: int
    text: str
    language: Language


def record_units(
    records: Sequence[SourceRecord], *, min_words: int, max_words: int, max_per_record: int
) -> list[RecordUnit]:
    """Sentences of each work's text, like `semantic_units` does for the suspect document.

    At most `max_per_record` sentences per work, so one long full text cannot make an
    analysis slow; abstracts are far below the limit.
    """
    units: list[RecordUnit] = []
    for record in records:
        text = record.text
        taken = 0
        for sentence in split_sentences(text, Span(0, len(text))):
            for piece in split_long(text, sentence, max_words):
                piece_text = text[piece.start : piece.end]
                if len(piece_text.split()) < min_words:
                    continue
                language = detect_text(piece_text) or Language.MIXED
                units.append(
                    RecordUnit(record_id(record), piece.start, piece.end, piece_text, language)
                )
                taken += 1
            if taken >= max_per_record:
                break
    return units


def nearest_units(
    suspect_vectors: Sequence[Sequence[float]],
    units: Sequence[RecordUnit],
    unit_vectors: Sequence[Sequence[float]],
    top_k: int,
) -> list[list[Neighbour]]:
    """Top-k external sentences for each suspect vector (unit vectors: cosine = dot)."""
    if not units or not suspect_vectors:
        return [[] for _ in suspect_vectors]
    scores = (
        np.asarray(suspect_vectors, dtype=np.float32) @ np.asarray(unit_vectors, dtype=np.float32).T
    )
    k = min(top_k, len(units))
    best = np.argsort(-scores, axis=1)[:, :k]
    return [
        [
            Neighbour(
                units[j].record, units[j].start, units[j].end, units[j].language, float(row[j])
            )
            for j in best_row
        ]
        for row, best_row in zip(scores, best, strict=True)
    ]


def exact_against_records(
    suspects: Sequence[SuspectChunk], records: Sequence[SourceRecord], config: FingerprintConfig
) -> list[ExactMatch]:
    """Copied runs of MIN_MATCH_WORDS+ words between suspect chunks and external works."""
    sources = {
        record_id(r): SourceChunk(record_id(r), record_id(r), r.text) for r in records if r.text
    }
    source_prints = {key: fingerprints(chunk.text, config) for key, chunk in sources.items()}
    candidates: dict[uuid.UUID, set[uuid.UUID]] = {}
    for suspect in suspects:
        prints = fingerprints(suspect.text, config)
        found = {key for key, values in source_prints.items() if prints & values}
        if found:
            candidates[suspect.id] = found
    return find_exact_matches(suspects, sources, candidates, config)
