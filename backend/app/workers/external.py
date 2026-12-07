"""External-sources stage of the analysis job (pipeline step 4c, ADR 0006).

1. Pick a few passages spread over the document.
2. The LLM turns each into search queries (only that passage is sent). Without an LLM, the
   document title is the query.
3. Search OpenAlex, Crossref and CORE (cached; a failing source is skipped).
4. Compare the works found with the document: exact copies and semantic/cross-lingual matches.

Nothing here can fail the analysis: every problem ends as "fewer external matches", and the
snapshot records what happened.
"""

from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.detection.exact import SuspectChunk
from app.detection.external import (
    exact_against_records,
    nearest_units,
    record_id,
    record_units,
)
from app.detection.fingerprint import FingerprintConfig
from app.detection.merge import Candidate
from app.detection.semantic import SemanticUnit, semantic_candidates
from app.domain.enums import MatchType
from app.embeddings import Embedder
from app.llm import LLM, LLMError
from app.llm.queries import PROMPT_VERSION, write_queries
from app.models.chunk import Chunk
from app.models.document import Document
from app.sources.base import Source, SourceRecord
from app.sources.search import search_sources

logger = logging.getLogger(__name__)
MIN_PASSAGE_WORDS = 25  # shorter chunks (headings, lists) make poor queries
MAX_SENTENCES_PER_RECORD = 400  # keeps long open-access full texts from slowing an analysis
EMBED_BATCH = 64

Progress = Callable[[int, int], None]


def external_snapshot(settings: Settings) -> dict[str, Any]:
    return {
        "enabled": settings.external_sources_enabled,
        "sources": ["openalex", "crossref", "core"],
        "query_passages": settings.external_query_passages,
        "results_per_query": settings.external_results_per_query,
        "max_records": settings.external_max_records,
        "cache_days": settings.external_cache_days,
        "query_prompt_version": PROMPT_VERSION,
        "max_sentences_per_record": MAX_SENTENCES_PER_RECORD,
        # Whether keys were set (never the keys themselves): they change what sources return.
        "openalex_api_key": bool(settings.openalex_api_key.get_secret_value()),
        "core_full_text": bool(settings.core_api_key.get_secret_value()),
    }


@dataclass
class ExternalRun:
    candidates: list[Candidate] = field(default_factory=list)
    records: dict[str, SourceRecord] = field(default_factory=dict)  # str(record_id) -> work
    report: dict[str, Any] = field(default_factory=lambda: {"status": "disabled"})


def find_external(
    session: Session,
    document: Document,
    units: Sequence[SemanticUnit],
    vectors: Sequence[Sequence[float]],
    *,
    snapshot: dict[str, Any],
    exact: dict[str, Any],
    semantic: dict[str, Any],
    embedder: Embedder,
    llm: LLM | None,
    sources: Sequence[Source],
    now: datetime,
    progress: Progress,
) -> ExternalRun:
    if not snapshot.get("enabled") or snapshot["query_passages"] == 0 or not sources:
        return ExternalRun()
    passages = query_passages(session, document.id, snapshot["query_passages"])
    queries, query_source = _queries(llm, passages, document.title)
    progress(1, 4)
    if not queries:
        return ExternalRun(report={"status": "no_queries", "queries": 0, "queries_from": "none"})
    found = search_sources(
        session,
        sources,
        queries,
        per_query=snapshot["results_per_query"],
        max_records=snapshot["max_records"],
        cache_days=snapshot["cache_days"],
        now=now,
    )
    progress(2, 4)
    records = {str(record_id(r)): r for r in found.records}
    config = FingerprintConfig(
        shingle_size=exact["shingle_size"], min_match_words=exact["min_match_words"]
    )
    candidates = [
        Candidate(
            chunk_id=m.suspect_chunk_id,
            start=m.start,
            end=m.end,
            source_id=str(m.source_document_id),
            source_start=m.source_start,
            source_end=m.source_end,
            match_type=MatchType.EXACT,
            similarity=m.similarity,
        )
        for m in exact_against_records(_suspects(session, document.id), found.records, config)
    ]
    external_units = record_units(
        found.records,
        min_words=semantic["min_words"],
        max_words=semantic["max_words"],
        max_per_record=MAX_SENTENCES_PER_RECORD,
    )
    unit_vectors: list[list[float]] = []
    for start in range(0, len(external_units), EMBED_BATCH):
        batch = external_units[start : start + EMBED_BATCH]
        unit_vectors.extend(embedder.embed([u.text for u in batch]))
    progress(3, 4)
    neighbours = nearest_units(vectors, external_units, unit_vectors, semantic["top_k"])
    exact_spans: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for candidate in candidates:
        exact_spans[candidate.source_id].append((candidate.start, candidate.end))
    candidates += semantic_candidates(
        units, neighbours, semantic["candidate_threshold"], exact_spans
    )
    progress(4, 4)
    report = {
        "status": "completed",
        "queries": len(queries),
        "queries_from": query_source,
        "records": len(records),
        "sentences_compared": len(external_units),
        "sources": {
            name: {
                "searched": s.searched,
                "from_cache": s.from_cache,
                "records": s.records,
                "error": s.error,
            }
            for name, s in found.status.items()
        },
    }
    return ExternalRun(candidates, records, report)


def query_passages(session: Session, document_id: uuid.UUID, count: int) -> list[str]:
    """`count` counted chunks spread evenly over the document (long enough to describe it)."""
    texts = [
        text
        for (text,) in session.execute(
            select(Chunk.text)
            .where(Chunk.document_id == document_id, ~Chunk.excluded)
            .order_by(Chunk.index)
        )
        if len(text.split()) >= MIN_PASSAGE_WORDS
    ]
    if len(texts) <= count:
        return texts
    step = (len(texts) - 1) / max(count - 1, 1)
    return [texts[round(i * step)] for i in range(count)]


def _queries(llm: LLM | None, passages: Sequence[str], title: str) -> tuple[list[str], str]:
    queries: list[str] = []
    if llm is not None:
        try:
            for passage in passages:
                for query in write_queries(llm, passage):
                    if query.lower() not in {q.lower() for q in queries}:
                        queries.append(query)
        except LLMError:
            logger.warning("LLM unavailable while writing queries", exc_info=True)
        if queries:
            return queries, "llm"
    if len(title.split()) >= 2:
        return [title], "title"
    return [], "none"


def _suspects(session: Session, document_id: uuid.UUID) -> list[SuspectChunk]:
    return [
        SuspectChunk(chunk_id, text, start)
        for chunk_id, text, start in session.execute(
            select(Chunk.id, Chunk.text, Chunk.start_char)
            .where(Chunk.document_id == document_id, ~Chunk.excluded)
            .order_by(Chunk.index)
        )
    ]
