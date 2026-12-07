"""Word shingles and winnowed fingerprints for exact and near-exact matching (ADR 0004).

A shingle is a run of `shingle_size` consecutive words. Winnowing keeps the smallest shingle hash
in every window of `window` consecutive shingles. With `window = min_match_words - shingle_size
+ 1`, any run of `min_match_words` or more words shared by two texts leaves at least one shared
fingerprint, so the index never misses a copy of that length.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass

# Bump when tokenising or hashing changes: stored fingerprints of another version never match.
NORMALISATION_VERSION = 1
_WORD = re.compile(r"\w+")


@dataclass(frozen=True)
class FingerprintConfig:
    shingle_size: int
    min_match_words: int

    def __post_init__(self) -> None:
        if not 0 < self.shingle_size <= self.min_match_words:
            raise ValueError("need 0 < shingle_size <= min_match_words")

    @property
    def window(self) -> int:
        return self.min_match_words - self.shingle_size + 1

    @property
    def scheme(self) -> str:
        """Stored with every fingerprint; the index only compares fingerprints of one scheme."""
        return f"k{self.shingle_size}-m{self.min_match_words}-v{NORMALISATION_VERSION}"


@dataclass(frozen=True)
class Token:
    word: str  # case-folded
    start: int  # offsets in the text given to `tokenize`
    end: int


@dataclass(frozen=True)
class Comparison:
    """How much of a suspect text was copied from one source text."""

    matched_words: int  # suspect words inside shared runs of at least min_match_words
    total_words: int
    longest_run_words: int
    start: int  # character span of the copied part (first to last shared run)
    end: int

    @property
    def coverage(self) -> float:
        return self.matched_words / self.total_words


def tokenize(text: str) -> list[Token]:
    """Words without punctuation, case-folded. Kiswahili and English use the same rule."""
    return [Token(m.group().casefold(), m.start(), m.end()) for m in _WORD.finditer(text)]


def shingle_hashes(tokens: Sequence[Token], shingle_size: int) -> list[int]:
    """One signed 64-bit hash per shingle, in text order (fits a PostgreSQL BIGINT)."""
    return [
        _hash(" ".join(t.word for t in tokens[i : i + shingle_size]))
        for i in range(len(tokens) - shingle_size + 1)
    ]


def winnow(hashes: Sequence[int], window: int) -> set[int]:
    """The smallest hash of every window. Texts shorter than one window keep their minimum."""
    if not hashes:
        return set()
    if len(hashes) <= window:
        return {min(hashes)}
    return {min(hashes[i : i + window]) for i in range(len(hashes) - window + 1)}


def fingerprints(text: str, config: FingerprintConfig) -> set[int]:
    return winnow(shingle_hashes(tokenize(text), config.shingle_size), config.window)


def compare(suspect: str, source: str, config: FingerprintConfig) -> Comparison | None:
    """Shared runs of at least `min_match_words` words, or None when there are none."""
    tokens = tokenize(suspect)
    hashes = shingle_hashes(tokens, config.shingle_size)
    source_hashes = set(shingle_hashes(tokenize(source), config.shingle_size))
    covered: set[int] = set()
    longest = 0
    first_word = last_word = None
    for first, last in _shared_runs(hashes, source_hashes):
        words = last - first + config.shingle_size
        if words < config.min_match_words:
            continue
        end_word = last + config.shingle_size - 1
        covered.update(range(first, end_word + 1))
        longest = max(longest, words)
        first_word = first if first_word is None else first_word
        last_word = end_word
    if first_word is None or last_word is None:
        return None
    return Comparison(
        matched_words=len(covered),
        total_words=len(tokens),
        longest_run_words=longest,
        start=tokens[first_word].start,
        end=tokens[last_word].end,
    )


def _shared_runs(hashes: Sequence[int], other: set[int]) -> list[tuple[int, int]]:
    """Maximal runs of consecutive shingle positions whose hash is also in `other`."""
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for i, value in enumerate(hashes):
        if value in other:
            start = i if start is None else start
        elif start is not None:
            runs.append((start, i - 1))
            start = None
    if start is not None:
        runs.append((start, len(hashes) - 1))
    return runs


def _hash(shingle: str) -> int:
    digest = hashlib.blake2b(shingle.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=True)
