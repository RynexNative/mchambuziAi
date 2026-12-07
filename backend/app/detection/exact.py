"""Exact and near-exact matches between a suspect document and repository chunks.

Pure functions: the worker loads chunks and index rows from the database and passes them in.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from app.detection.fingerprint import FingerprintConfig, compare


@dataclass(frozen=True)
class SuspectChunk:
    id: uuid.UUID
    text: str
    start: int = 0  # offset of the chunk in its document's text


@dataclass(frozen=True)
class SourceChunk:
    id: uuid.UUID
    document_id: uuid.UUID
    text: str
    start: int = 0


@dataclass(frozen=True)
class ExactMatch:
    suspect_chunk_id: uuid.UUID
    source_chunk_id: uuid.UUID
    source_document_id: uuid.UUID
    similarity: float  # share of the suspect chunk's words inside copied runs
    matched_words: int
    start: int  # copied text: first to last shared run, in the suspect document
    end: int
    source_start: int  # the same text in the source document
    source_end: int


def candidates_by_chunk(
    suspect_fingerprints: Mapping[uuid.UUID, set[int]],
    index_rows: Iterable[tuple[int, uuid.UUID]],
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """Suspect chunk id -> source chunk ids sharing at least one fingerprint with it."""
    sources_by_hash: dict[int, set[uuid.UUID]] = defaultdict(set)
    for value, source_chunk_id in index_rows:
        sources_by_hash[value].add(source_chunk_id)
    candidates: dict[uuid.UUID, set[uuid.UUID]] = {}
    for chunk_id, values in suspect_fingerprints.items():
        found = set().union(*(sources_by_hash.get(v, set()) for v in values))
        if found:
            candidates[chunk_id] = found
    return candidates


def find_exact_matches(
    suspects: Sequence[SuspectChunk],
    sources: Mapping[uuid.UUID, SourceChunk],
    candidates: Mapping[uuid.UUID, set[uuid.UUID]],
    config: FingerprintConfig,
) -> list[ExactMatch]:
    """Verify every candidate pair; keep the best source chunk per suspect chunk and document.

    Repository chunks overlap (sliding windows), so one copied sentence usually sits in two
    source chunks. Keeping one match per source document avoids counting it twice.
    """
    matches: list[ExactMatch] = []
    for suspect in suspects:
        best: dict[uuid.UUID, ExactMatch] = {}
        for source_id in sorted(candidates.get(suspect.id, ())):
            source = sources.get(source_id)
            if source is None:
                continue
            result = compare(suspect.text, source.text, config)
            if result is None:
                continue
            # Shared runs are the same word sequences on both sides, so this is never None.
            in_source = compare(source.text, suspect.text, config) or result
            match = ExactMatch(
                suspect_chunk_id=suspect.id,
                source_chunk_id=source.id,
                source_document_id=source.document_id,
                similarity=round(result.coverage, 4),
                matched_words=result.matched_words,
                start=suspect.start + result.start,
                end=suspect.start + result.end,
                source_start=source.start + in_source.start,
                source_end=source.start + in_source.end,
            )
            current = best.get(source.document_id)
            if current is None or match.matched_words > current.matched_words:
                best[source.document_id] = match
        matches.extend(best.values())
    return matches
