"""Join overlapping or touching matches from one source into passages.

Neighbouring chunks overlap (sliding windows), so one copied paragraph produces several matches.
Two matches become one passage when they come from the same source with the same match type,
and they overlap or are separated only by whitespace on both sides: in the submitted text and
in the source text. A student who stitches together sentences from distant parts of a source
gets one passage per part, so the report shows each part where it came from.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from app.domain.enums import MatchType


@dataclass(frozen=True)
class Candidate:
    chunk_id: uuid.UUID  # suspect chunk where the matched text starts
    start: int  # matched span in the suspect document's text
    end: int
    source_id: str  # one source document (repository id, DOI, URL)
    source_start: int  # matched span in that source's text
    source_end: int
    match_type: MatchType
    similarity: float


def merge_candidates(
    candidates: Sequence[Candidate], suspect_text: str, source_texts: Mapping[str, str]
) -> list[Candidate]:
    """Passages in document order. A passage keeps its first chunk and its best similarity."""
    groups: dict[tuple[str, MatchType], list[Candidate]] = defaultdict(list)
    for candidate in candidates:
        groups[(candidate.source_id, candidate.match_type)].append(candidate)
    passages: list[Candidate] = []
    for (source_id, _), group in groups.items():
        source_text = source_texts[source_id]
        group.sort(key=lambda c: (c.start, c.end))
        current = group[0]
        for candidate in group[1:]:
            if _touch(
                suspect_text, current.start, current.end, candidate.start, candidate.end
            ) and (
                _touch(
                    source_text,
                    current.source_start,
                    current.source_end,
                    candidate.source_start,
                    candidate.source_end,
                )
            ):
                current = replace(
                    current,
                    end=max(current.end, candidate.end),
                    source_start=min(current.source_start, candidate.source_start),
                    source_end=max(current.source_end, candidate.source_end),
                    similarity=max(current.similarity, candidate.similarity),
                )
            else:
                passages.append(current)
                current = candidate
        passages.append(current)
    return sorted(passages, key=lambda p: (p.start, p.source_id, p.match_type.value))


def _touch(text: str, start: int, end: int, other_start: int, other_end: int) -> bool:
    """True when two spans overlap or only whitespace separates them."""
    first_end, second_start = (end, other_start) if start <= other_start else (other_end, start)
    return second_start <= first_end or not text[first_end:second_start].strip()
