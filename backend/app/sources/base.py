"""External source interface: search a scholarly index, get back works with text to compare.

Connectors only translate one HTTP API into `SourceRecord`s. They raise `SourceError` on any
failure (network, rate limit, bad response); callers skip that source and go on. Caching and
the decision which sources to use live in `app.sources.search`.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from html import unescape
from typing import Any, Protocol

from app.domain.enums import SourceType

# Long enough for an abstract or an open-access full text, short enough to embed quickly.
MAX_RECORD_CHARS = 200_000


class SourceError(Exception):
    """The source could not answer. Not fatal: the analysis continues without it."""


@dataclass(frozen=True)
class SourceRecord:
    source_type: SourceType
    ref: str  # DOI when known, else a URL (Match.source_ref)
    title: str | None
    url: str | None
    abstract: str  # may be empty
    full_text: str = ""  # open-access full text (CORE with an API key), else empty

    @property
    def text(self) -> str:
        """What is compared: the full text when we have it, else the abstract."""
        return self.full_text or self.abstract

    def to_json(self) -> dict[str, Any]:
        return {**asdict(self), "source_type": self.source_type.value}

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> SourceRecord:
        return cls(**{**data, "source_type": SourceType(data["source_type"])})


class Source(Protocol):
    @property
    def source_type(self) -> SourceType: ...

    def search(self, query: str, limit: int) -> list[SourceRecord]:
        """Works matching `query`, best first. Raises SourceError on failure."""
        ...


def doi_ref(doi: str | None) -> str | None:
    """'https://doi.org/10.1/x' or '10.1/X' -> '10.1/x' (DOIs are case-insensitive)."""
    if not doi:
        return None
    doi = doi.strip().lower().removeprefix("https://doi.org/").removeprefix("http://doi.org/")
    return doi or None


_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")


def clean_text(text: str | None) -> str:
    """Strip JATS/HTML tags and entities, collapse whitespace, cap the length."""
    if not text:
        return ""
    text = _SPACE.sub(" ", unescape(_TAG.sub(" ", text))).strip()
    return text[:MAX_RECORD_CHARS]
