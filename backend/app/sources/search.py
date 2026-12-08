"""Search every configured external source for a list of queries, with a database cache.

Failure rules (the user's requirement: external sources never stop an analysis):

- a source that fails (network error, rate limit, missing key) is skipped for the rest of the
  analysis, and its failure is reported;
- a missing OPENALEX_MAILTO or API key only changes how a source is called, never whether the
  analysis runs.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import httpx2 as httpx
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.external_cache import ExternalCache
from app.sources.base import Source, SourceError, SourceRecord
from app.sources.core import Core
from app.sources.crossref import Crossref
from app.sources.openalex import OpenAlex

logger = logging.getLogger(__name__)
USER_AGENT = "MchambuziAI/0.1 (plagiarism detection research prototype)"


def build_sources(settings: Settings, client: httpx.Client | None = None) -> list[Source]:
    """OpenAlex and Crossref always; CORE always (abstracts without a key, full text with)."""
    http = client or httpx.Client(
        timeout=settings.external_timeout_seconds,
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
    )
    return [
        OpenAlex(http, settings.openalex_api_key.get_secret_value(), settings.openalex_mailto),
        Crossref(http, settings.openalex_mailto),
        Core(http, settings.core_api_key.get_secret_value()),
    ]


@dataclass
class SourceStatus:
    searched: int = 0
    from_cache: int = 0
    records: int = 0
    error: str | None = None


@dataclass
class SearchResult:
    records: list[SourceRecord]
    status: dict[str, SourceStatus] = field(default_factory=dict)


def cache_key(source: str, query: str, limit: int) -> str:
    normalised = " ".join(query.lower().split())
    return hashlib.sha256(f"{source}|{limit}|{normalised}".encode()).hexdigest()


def search_sources(
    session: Session,
    sources: Sequence[Source],
    queries: Sequence[str],
    *,
    per_query: int,
    max_records: int,
    cache_days: int,
    now: datetime,
) -> SearchResult:
    """Works for `queries`, deduplicated by reference, at most `max_records`.

    Results are taken round-robin (query by query, source by source) so every query gets a
    share before the limit is reached.
    """
    status = {s.source_type.value: SourceStatus() for s in sources}
    per_search: list[list[SourceRecord]] = []
    for query in queries:
        for source in sources:
            state = status[source.source_type.value]
            if state.error:
                continue  # failed once in this analysis: do not wait for it again
            try:
                found, cached = _cached_search(session, source, query, per_query, cache_days, now)
            except SourceError as error:
                logger.warning("external source skipped: %s", error)
                state.error = str(error)[:200]
                continue
            state.searched += 1
            state.from_cache += cached
            per_search.append(found)
    records = _round_robin(per_search, max_records)
    for record in records:
        status[record.source_type.value].records += 1
    return SearchResult(records, status)


def _cached_search(
    session: Session, source: Source, query: str, limit: int, cache_days: int, now: datetime
) -> tuple[list[SourceRecord], bool]:
    name = source.source_type.value
    key = cache_key(name, query, limit)
    entry = session.get(ExternalCache, key)
    if entry is not None and _aware(entry.fetched_at) > now - timedelta(days=cache_days):
        return [SourceRecord.from_json(r) for r in entry.records], True
    found = source.search(query, limit)
    session.merge(
        ExternalCache(
            key=key,
            source=name,
            query=query[:500],
            records=[r.to_json() for r in found],
            fetched_at=now,
        )
    )
    session.flush()
    return found, False


def _round_robin(lists: Sequence[Sequence[SourceRecord]], limit: int) -> list[SourceRecord]:
    """Interleave result lists, keep the longest text when two sources return one work."""
    chosen: dict[str, SourceRecord] = {}
    depth = max((len(items) for items in lists), default=0)
    for position in range(depth):
        for items in lists:
            if position >= len(items):
                continue
            record = items[position]
            key = record.ref.lower()
            current = chosen.get(key)
            if current is None:
                if len(chosen) >= limit:
                    continue
                chosen[key] = record
            elif len(record.text) > len(current.text):
                chosen[key] = record
    return list(chosen.values())


def _aware(moment: datetime) -> datetime:
    """SQLite returns naive datetimes; they are stored in UTC."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)
