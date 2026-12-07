"""Analysis job: compare one document with the comparison repository.

Phase 2 runs exact matching only (winnowed shingles, ADR 0004). The job reads its settings from
the analysis' `config_snapshot`, so what is stored is exactly what was used.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import ColumnElement, delete, func, insert, select, true
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import get_session_factory
from app.detection.exact import (
    ExactMatch,
    SourceChunk,
    SuspectChunk,
    candidates_by_chunk,
    find_exact_matches,
)
from app.detection.fingerprint import FingerprintConfig, fingerprints
from app.domain.enums import AnalysisStatus, MatchType, SourceType, Verdict
from app.models.analysis import Analysis
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.fingerprint import ChunkFingerprint
from app.models.match import Match
from app.workers.fingerprints import fingerprint_config

logger = logging.getLogger(__name__)
DETECTION_VERSION = 1  # bump when detection logic changes in a way that changes results
GENERIC_ERROR = "The analysis failed. Try again, or contact an admin."
QUERY_BATCH = 5000  # keeps every IN (...) list well under PostgreSQL's parameter limit


def config_snapshot(settings: Settings) -> dict[str, Any]:
    """Models, versions and thresholds this analysis uses (CLAUDE.md principle 5)."""
    fingerprint = fingerprint_config(settings)
    return {
        "detection_version": DETECTION_VERSION,
        "repository_scope": settings.repository_scope,
        "chunking": {
            "window_sentences": settings.chunk_window_sentences,
            "stride_sentences": settings.chunk_stride_sentences,
            "max_words": settings.chunk_max_words,
        },
        "exact": {
            "method": "winnowing",
            "shingle_size": fingerprint.shingle_size,
            "min_match_words": fingerprint.min_match_words,
            "winnow_window": fingerprint.window,
            "scheme": fingerprint.scheme,
        },
    }


def analyse_document(analysis_id: str) -> None:
    """RQ job entry point."""
    with get_session_factory()() as session:
        run_analysis(session, uuid.UUID(analysis_id))


def run_analysis(session: Session, analysis_id: uuid.UUID) -> None:
    analysis = session.get(Analysis, analysis_id)
    if analysis is None:
        logger.warning("analysis %s no longer exists", analysis_id)
        return
    try:
        _run(session, analysis)
    except Exception:
        logger.exception("analysis %s failed", analysis_id)
        session.rollback()
        analysis.status = AnalysisStatus.FAILED
        analysis.stage = None
        analysis.error = GENERIC_ERROR
        session.commit()


def _run(session: Session, analysis: Analysis) -> None:
    snapshot = analysis.config_snapshot
    config = FingerprintConfig(
        shingle_size=snapshot["exact"]["shingle_size"],
        min_match_words=snapshot["exact"]["min_match_words"],
    )
    _progress(session, analysis, AnalysisStatus.RUNNING, "detection", 10)
    document = session.get_one(Document, analysis.document_id)
    in_scope = _repository_filter(document, snapshot["repository_scope"])

    suspects = [
        SuspectChunk(chunk_id, text)
        for chunk_id, text in session.execute(
            select(Chunk.id, Chunk.text)
            .where(Chunk.document_id == document.id, ~Chunk.excluded)
            .order_by(Chunk.index)
        )
    ]
    suspect_fingerprints = {s.id: fingerprints(s.text, config) for s in suspects}
    index_rows = _index_rows(
        session, set().union(*suspect_fingerprints.values()), config.scheme, in_scope
    )
    candidates = candidates_by_chunk(suspect_fingerprints, index_rows)
    _progress(session, analysis, AnalysisStatus.RUNNING, "detection", 50)

    sources = _source_chunks(session, set().union(*candidates.values()))
    matches = find_exact_matches(suspects, sources, candidates, config)
    _save_matches(session, analysis, matches, sources)

    analysis.config_snapshot = {
        **snapshot,
        "repository_documents": _repository_size(session, config.scheme, in_scope),
    }
    analysis.status = AnalysisStatus.COMPLETED
    analysis.progress = 100
    analysis.stage = None
    analysis.error = None
    analysis.completed_at = datetime.now(UTC)
    session.commit()
    logger.info("analysis %s: %d exact matches", analysis.id, len(matches))


def _repository_filter(document: Document, scope: str) -> ColumnElement[bool]:
    """Repository documents this document may be compared with: never itself."""
    in_scope = (
        true()
        if scope == "all"
        else Document.institution_id.is_not_distinct_from(document.institution_id)
    )
    return Document.in_repository & (Document.id != document.id) & in_scope


def _index_rows(
    session: Session, values: set[int], scheme: str, in_scope: ColumnElement[bool]
) -> list[tuple[int, uuid.UUID]]:
    rows: list[tuple[int, uuid.UUID]] = []
    for batch in _batches(sorted(values)):
        result = session.execute(
            select(ChunkFingerprint.fingerprint, ChunkFingerprint.chunk_id)
            .join(Document, Document.id == ChunkFingerprint.document_id)
            .where(
                ChunkFingerprint.fingerprint.in_(batch),
                ChunkFingerprint.scheme == scheme,
                in_scope,
            )
        )
        rows.extend((value, chunk_id) for value, chunk_id in result)
    return rows


def _source_chunks(session: Session, ids: set[uuid.UUID]) -> dict[uuid.UUID, SourceChunk]:
    sources: dict[uuid.UUID, SourceChunk] = {}
    for batch in _batches(sorted(ids)):
        for chunk_id, document_id, text in session.execute(
            select(Chunk.id, Chunk.document_id, Chunk.text).where(Chunk.id.in_(batch))
        ):
            sources[chunk_id] = SourceChunk(chunk_id, document_id, text)
    return sources


def _save_matches(
    session: Session,
    analysis: Analysis,
    matches: Sequence[ExactMatch],
    sources: dict[uuid.UUID, SourceChunk],
) -> None:
    """Replace earlier matches of this analysis, so a re-run job is safe."""
    session.execute(delete(Match).where(Match.analysis_id == analysis.id))
    document_ids = {m.source_document_id for m in matches}
    titles: dict[uuid.UUID, str] = dict(
        session.execute(
            select(Document.id, Document.title).where(Document.id.in_(document_ids))
        ).all()  # a list of rows: dict() on the Result itself would treat it as a mapping
    )
    rows = [
        {
            "id": uuid.uuid4(),
            "analysis_id": analysis.id,
            "chunk_id": m.suspect_chunk_id,
            "source_type": SourceType.REPOSITORY,
            "source_ref": str(m.source_document_id),
            "source_title": titles.get(m.source_document_id),
            "source_text": sources[m.source_chunk_id].text,
            "match_type": MatchType.EXACT,
            "similarity": m.similarity,
            # Exact matches are not sent to the LLM; a human reviewer decides (principle 1).
            "verdict": Verdict.UNVERIFIED,
            "excluded_by_user": False,
        }
        for m in matches
    ]
    if rows:
        session.execute(insert(Match), rows)


def _repository_size(session: Session, scheme: str, in_scope: ColumnElement[bool]) -> int:
    """Repository documents compared, i.e. indexed with this scheme and in scope."""
    return (
        session.scalar(
            select(func.count(func.distinct(ChunkFingerprint.document_id)))
            .join(Document, Document.id == ChunkFingerprint.document_id)
            .where(ChunkFingerprint.scheme == scheme, in_scope)
        )
        or 0
    )


def _progress(
    session: Session, analysis: Analysis, status: AnalysisStatus, stage: str, progress: int
) -> None:
    analysis.status = status
    analysis.stage = stage
    analysis.progress = progress
    session.commit()


def _batches[T](items: Sequence[T]) -> Iterable[Sequence[T]]:
    for start in range(0, len(items), QUERY_BATCH):
        yield items[start : start + QUERY_BATCH]
