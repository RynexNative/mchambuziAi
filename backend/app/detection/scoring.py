"""Similarity score of an analysis (pipeline step 7). Pure: text, spans and matches in, numbers out.

similarity % = matched words / counted words, where

- counted words are the words of the document that sit in non-excluded chunks (excluded chunks
  cover references, the title page, cited quotations, ...: CLAUDE.md principle 4);
- matched words are counted words covered by at least one scoring match. A word covered by
  several matches or sources is counted once.

Per source, each source's own words are counted, so source percentages can add up to more than
the total when two sources cover the same passage. Per match type, each matched word goes to one
type only (exact before translation before paraphrase), so the type breakdown adds up to the
total.
"""

from __future__ import annotations

import bisect
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from app.domain.enums import MatchType, SourceType, Verdict

_WORD = re.compile(r"\S+")

# Which type a word counts as when matches of several types cover it.
TYPE_PRECEDENCE: tuple[MatchType, ...] = (
    MatchType.EXACT,
    MatchType.TRANSLATION,
    MatchType.PARAPHRASE,
)
SCORING_VERDICTS = frozenset({Verdict.PLAGIARISM, Verdict.UNVERIFIED})

Interval = tuple[int, int]  # [start, end) character offsets


@dataclass(frozen=True)
class ScoredMatch:
    start: int
    end: int
    source_type: SourceType
    source_ref: str
    source_title: str | None
    match_type: MatchType


# Counted words covered by some matches.
MatchedBy = Callable[[Iterable[ScoredMatch]], set[int]]


@dataclass(frozen=True)
class SourceScore:
    source_type: SourceType
    source_ref: str
    source_title: str | None
    matched_words: int
    percent: float


@dataclass(frozen=True)
class Score:
    total_words: int
    matched_words: int
    similarity_percent: float
    by_source: list[SourceScore]  # largest first
    by_type: dict[MatchType, float]  # every type present, 0 when absent


def counts_toward_score(verdict: Verdict, excluded_by_user: bool) -> bool:
    """Matches the LLM set aside, or the reviewer excluded, do not count."""
    return verdict in SCORING_VERDICTS and not excluded_by_user


def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Sorted, non-overlapping union. Touching intervals are joined."""
    merged: list[Interval] = []
    for start, end in sorted(i for i in intervals if i[1] > i[0]):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def word_starts(text: str) -> list[int]:
    return [m.start() for m in _WORD.finditer(text)]


def words_in(starts: Sequence[int], intervals: Sequence[Interval]) -> list[int]:
    """Indexes (into `starts`) of the words that begin inside the merged `intervals`."""
    found: list[int] = []
    for start, end in intervals:
        first = bisect.bisect_left(starts, start)
        last = bisect.bisect_left(starts, end)
        found.extend(range(first, last))
    return found


def percent(part: int, whole: int) -> float:
    return round(100 * part / whole, 2) if whole else 0.0


def score(text: str, counted_spans: Iterable[Interval], matches: Sequence[ScoredMatch]) -> Score:
    starts = word_starts(text)
    counted = set(words_in(starts, merge_intervals(counted_spans)))
    total = len(counted)

    def matched_by(selected: Iterable[ScoredMatch]) -> set[int]:
        spans = merge_intervals((m.start, m.end) for m in selected)
        return counted.intersection(words_in(starts, spans))

    matched = matched_by(matches)
    return Score(
        total_words=total,
        matched_words=len(matched),
        similarity_percent=percent(len(matched), total),
        by_source=_by_source(matches, matched_by, total),
        by_type=_by_type(matches, matched_by, total),
    )


def _by_source(
    matches: Sequence[ScoredMatch], matched_by: MatchedBy, total: int
) -> list[SourceScore]:
    groups: dict[tuple[SourceType, str], list[ScoredMatch]] = {}
    for match in matches:
        groups.setdefault((match.source_type, match.source_ref), []).append(match)
    sources = []
    for (source_type, source_ref), group in groups.items():
        words = len(matched_by(group))
        title = next((m.source_title for m in group if m.source_title), None)
        sources.append(SourceScore(source_type, source_ref, title, words, percent(words, total)))
    return sorted(sources, key=lambda s: (-s.matched_words, s.source_type, s.source_ref))


def _by_type(
    matches: Sequence[ScoredMatch], matched_by: MatchedBy, total: int
) -> dict[MatchType, float]:
    taken: set[int] = set()
    result: dict[MatchType, float] = {}
    for match_type in TYPE_PRECEDENCE:
        words = matched_by(m for m in matches if m.match_type is match_type) - taken
        taken |= words
        result[match_type] = percent(len(words), total)
    return result
