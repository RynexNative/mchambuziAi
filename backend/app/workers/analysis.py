"""Analysis job: compare one document with the comparison repository.

Stages: exact (winnowed shingles, ADR 0004), semantic (sentence embeddings, ADR 0005),
external sources (ADR 0006), merging matches into passages, then LLM verification of semantic
passages (ADR 0006). The job reads its
settings from the analysis' `config_snapshot`, so what is stored is exactly what was used. It
adds the embedding model's exact revision and how verification went.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import ColumnElement, delete, func, insert, select, true
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.config import Settings, get_settings
from app.core.db import get_session_factory
from app.detection.exact import (
    ExactMatch,
    SourceChunk,
    SuspectChunk,
    candidates_by_chunk,
    find_exact_matches,
)
from app.detection.fingerprint import FingerprintConfig, fingerprints
from app.detection.merge import Candidate, merge_candidates
from app.detection.scoring import counts_toward_score
from app.detection.semantic import SemanticUnit, semantic_candidates
from app.domain.enums import AnalysisStatus, MatchType, SourceType, Verdict
from app.embeddings import Embedder, get_embedder
from app.llm import LLM, LLMError, get_llm
from app.llm.summary import summarize_report, summary_snapshot
from app.llm.verify import Verification
from app.models.analysis import Analysis
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.embedding import SentenceEmbedding
from app.models.fingerprint import ChunkFingerprint
from app.models.match import Match
from app.reports.builder import build_report
from app.reports.pdf_context import coverage_lines
from app.schemas.match import MatchRead
from app.sources.base import Source, SourceRecord
from app.sources.search import build_sources
from app.workers.embeddings import check_dimension, document_units, nearest
from app.workers.external import ExternalRun, external_snapshot, find_external
from app.workers.fingerprints import fingerprint_config
from app.workers.verification import (
    LLMFactory,
    connect_llm,
    verification_snapshot,
    verify_passages,
)

logger = logging.getLogger(__name__)
DETECTION_VERSION = 2  # bump when detection logic changes in a way that changes results
GENERIC_ERROR = "The analysis failed. Try again, or contact an admin."
QUERY_BATCH = 5000  # keeps every IN (...) list well under PostgreSQL's parameter limit
EMBED_BATCH = 64  # sentences per progress step

EmbedderFactory = Callable[[], Embedder]
SourcesFactory = Callable[[], Sequence[Source]]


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
        "semantic": {
            "unit": "sentence",
            "embedding_model": settings.embedding_model,
            "embedding_revision": None,  # filled in by the job with the revision it loaded
            "candidate_threshold": settings.semantic_candidate_threshold,
            "top_k": settings.semantic_top_k,
            "min_words": settings.semantic_min_words,
            "max_words": settings.chunk_max_words,
        },
        "external": external_snapshot(settings),
        "verification": verification_snapshot(settings),
    }


def analyse_document(analysis_id: str) -> None:
    """RQ job entry point."""
    settings = get_settings()
    with get_session_factory()() as session:
        run_analysis(
            session,
            uuid.UUID(analysis_id),
            lambda: get_embedder(settings),
            lambda: get_llm(settings),
            lambda: build_sources(settings),
        )


def run_analysis(
    session: Session,
    analysis_id: uuid.UUID,
    embedder: EmbedderFactory,
    llm: LLMFactory | None = None,
    sources: SourcesFactory | None = None,
) -> None:
    """Run one analysis. Without `llm`, semantic passages stay unverified; without `sources`,
    external sources are not searched."""
    analysis = session.get(Analysis, analysis_id)
    if analysis is None:
        logger.warning("analysis %s no longer exists", analysis_id)
        return
    try:
        _run(session, analysis, embedder, llm, sources)
    except Exception:
        logger.exception("analysis %s failed", analysis_id)
        session.rollback()
        analysis.status = AnalysisStatus.FAILED
        analysis.stage = None
        analysis.error = GENERIC_ERROR
        session.commit()


def _run(
    session: Session,
    analysis: Analysis,
    embedder_factory: EmbedderFactory,
    llm_factory: LLMFactory | None,
    sources_factory: SourcesFactory | None,
) -> None:
    snapshot = analysis.config_snapshot
    document = session.get_one(Document, analysis.document_id)
    in_scope = _repository_filter(
        document, snapshot["repository_scope"], snapshot.get("library_categories")
    )

    clock = _Laps()
    _progress(session, analysis, "exact", 5)
    exact = _exact_matches(session, document, snapshot["exact"], in_scope)
    clock.lap("library_exact")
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
        for m in exact
    ]

    _progress(session, analysis, "semantic", 20)
    semantic = snapshot["semantic"]
    embedder = embedder_factory()
    if embedder.model_name != semantic["embedding_model"]:
        raise RuntimeError(
            f"analysis needs {semantic['embedding_model']}, worker has {embedder.model_name}"
        )
    check_dimension(embedder)
    clock.lap("model_load")
    units = document_units(
        session, document, max_words=semantic["max_words"], min_words=semantic["min_words"]
    )
    vectors: list[list[float]] = []
    for start in range(0, len(units), EMBED_BATCH):
        vectors.extend(embedder.embed([u.text for u in units[start : start + EMBED_BATCH]]))
        _progress(session, analysis, "semantic", 20 + 40 * len(vectors) // max(len(units), 1))
    clock.lap("embed_document")
    in_semantic_scope = in_scope & (SentenceEmbedding.embedding_model == embedder.model_name)
    neighbours = nearest(session, vectors, embedder.model_name, in_scope, semantic["top_k"])
    clock.lap("library_semantic")
    exact_spans: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for candidate in candidates:
        exact_spans[candidate.source_id].append((candidate.start, candidate.end))
    candidates += semantic_candidates(
        units, neighbours, semantic["candidate_threshold"], exact_spans
    )

    verification = snapshot.get("verification")  # analyses from before Phase 4 have none
    llm = connect_llm(llm_factory, verification)

    _progress(session, analysis, "external", 60)
    external = _external(
        session, analysis, document, units, vectors, embedder, llm, sources_factory
    )
    candidates += external.candidates
    clock.lap("external")

    _progress(session, analysis, "merging", 80)
    repository_ids = {
        uuid.UUID(c.source_id) for c in candidates if c.source_id not in external.records
    }
    texts = _texts(session, repository_ids | {document.id})
    source_texts = {str(k): v for k, v in texts.items()}
    source_texts.update({key: record.text for key, record in external.records.items()})
    passages = merge_candidates(candidates, texts[document.id], source_texts)
    clock.lap("merging")

    _progress(session, analysis, "verification", 82)
    run = verify_passages(
        passages,
        texts[document.id],
        source_texts,
        verification or {},
        llm,
        lambda done, total: _progress(session, analysis, "verification", 82 + 17 * done // total),
    )
    _save_matches(session, analysis, passages, source_texts, external.records, run.results)
    clock.lap("verification")

    analysis.config_snapshot = {
        **snapshot,
        "semantic": {**semantic, "embedding_revision": embedder.model_version},
        "repository_documents": _count_documents(
            session,
            ChunkFingerprint.document_id,
            in_scope,
            ChunkFingerprint.scheme == snapshot["exact"]["scheme"],
        ),
        "repository_documents_semantic": _count_documents(
            session, SentenceEmbedding.document_id, in_semantic_scope
        ),
        "external_result": external.report,
        "verification_result": {
            "status": run.status,
            "verified": len(run.results),
            "attempted": run.attempted,
            "invalid_output": run.invalid,
        },
    }
    _progress(session, analysis, "summary", 99)
    # An LLM that just failed during verification is not asked again (another timeout).
    summary_llm = None if run.status == "unavailable" else llm
    summary = _summary(session, analysis, texts[document.id], analysis.config_snapshot, summary_llm)
    clock.lap("summary")
    # A new dict, so SQLAlchemy sees the JSONB change.
    analysis.config_snapshot = {
        **analysis.config_snapshot,
        "summary": summary,
        "stage_seconds": clock.laps,  # where the time went; not a setting
    }
    analysis.status = AnalysisStatus.COMPLETED
    analysis.progress = 100
    analysis.stage = None
    analysis.error = None
    analysis.completed_at = datetime.now(UTC)
    session.commit()
    logger.info(
        "analysis %s: %d exact, %d candidates, %d passages",
        analysis.id,
        len(exact),
        len(candidates),
        len(passages),
    )


def _external(
    session: Session,
    analysis: Analysis,
    document: Document,
    units: Sequence[SemanticUnit],
    vectors: Sequence[Sequence[float]],
    embedder: Embedder,
    llm: LLM | None,
    sources_factory: SourcesFactory | None,
) -> ExternalRun:
    snapshot = analysis.config_snapshot
    settings = snapshot.get("external")
    if settings is None or sources_factory is None:
        return ExternalRun()
    return find_external(
        session,
        document,
        units,
        vectors,
        snapshot=settings,
        exact=snapshot["exact"],
        semantic=snapshot["semantic"],
        embedder=embedder,
        llm=llm,
        sources=sources_factory(),
        now=datetime.now(UTC),
        progress=lambda done, total: _progress(
            session, analysis, "external", 60 + 20 * done // total
        ),
    )


def _exact_matches(
    session: Session, document: Document, settings: dict[str, Any], in_scope: ColumnElement[bool]
) -> list[ExactMatch]:
    config = FingerprintConfig(
        shingle_size=settings["shingle_size"], min_match_words=settings["min_match_words"]
    )
    suspects = [
        SuspectChunk(chunk_id, text, start)
        for chunk_id, text, start in session.execute(
            select(Chunk.id, Chunk.text, Chunk.start_char)
            .where(Chunk.document_id == document.id, ~Chunk.excluded)
            .order_by(Chunk.index)
        )
    ]
    suspect_fingerprints = {s.id: fingerprints(s.text, config) for s in suspects}
    index_rows = _index_rows(
        session, set().union(*suspect_fingerprints.values()), config.scheme, in_scope
    )
    candidates = candidates_by_chunk(suspect_fingerprints, index_rows)
    sources = _source_chunks(session, set().union(*candidates.values()))
    return find_exact_matches(suspects, sources, candidates, config)


def _repository_filter(
    document: Document, scope: str, categories: list[dict[str, str]] | None = None
) -> ColumnElement[bool]:
    """Repository documents this document may be compared with: never itself.

    `categories` (from the snapshot) narrows the comparison to those library categories;
    None compares with the whole library (ADR 0010).
    """
    in_scope = (
        true()
        if scope == "all"
        else Document.institution_id.is_not_distinct_from(document.institution_id)
    )
    if categories:
        in_scope = in_scope & Document.category_id.in_([uuid.UUID(c["id"]) for c in categories])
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
        for chunk_id, document_id, text, start in session.execute(
            select(Chunk.id, Chunk.document_id, Chunk.text, Chunk.start_char).where(
                Chunk.id.in_(batch)
            )
        ):
            sources[chunk_id] = SourceChunk(chunk_id, document_id, text, start)
    return sources


def _texts(session: Session, ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
    rows = session.execute(
        select(Document.id, Document.extracted_text).where(Document.id.in_(ids))
    ).all()
    return {document_id: text or "" for document_id, text in rows}


def _save_matches(
    session: Session,
    analysis: Analysis,
    passages: Sequence[Candidate],
    source_texts: Mapping[str, str],
    external: Mapping[str, SourceRecord],
    verdicts: dict[int, Verification],
) -> None:
    """Replace earlier matches of this analysis, so a re-run job is safe."""
    session.execute(delete(Match).where(Match.analysis_id == analysis.id))
    document_ids = {uuid.UUID(p.source_id) for p in passages if p.source_id not in external}
    titles: dict[uuid.UUID, str] = dict(
        session.execute(
            select(Document.id, Document.title).where(Document.id.in_(document_ids))
        ).all()  # a list of rows: dict() on the Result itself would treat it as a mapping
    )
    rows = []
    for index, passage in enumerate(passages):
        verified = verdicts.get(index)
        record = external.get(passage.source_id)
        if record is not None:
            source_type, source_ref, title = record.source_type, record.ref, record.title
        else:
            source_type, source_ref = SourceType.REPOSITORY, passage.source_id
            title = titles.get(uuid.UUID(passage.source_id))
        rows.append(
            {
                "id": uuid.uuid4(),
                "analysis_id": analysis.id,
                "chunk_id": passage.chunk_id,
                "start_char": passage.start,
                "end_char": passage.end,
                "source_type": source_type,
                "source_ref": source_ref,
                "source_title": title,
                "source_text": source_texts[passage.source_id][
                    passage.source_start : passage.source_end
                ],
                "match_type": passage.match_type,
                "similarity": passage.similarity,
                # Exact copies, invalid LLM output and an unavailable LLM stay unverified:
                # a human reviewer decides.
                "verdict": Verdict(verified.verdict) if verified else Verdict.UNVERIFIED,
                "confidence": verified.confidence if verified else None,
                "explanation": verified.explanation if verified else None,
                "excluded_by_user": False,
            }
        )
    if rows:
        session.execute(insert(Match), rows)


def _summary(
    session: Session, analysis: Analysis, text: str, snapshot: dict[str, Any], llm: LLM | None
) -> dict[str, Any]:
    """The AI overview of the whole report (stored in the snapshot, so no migration)."""
    session.flush()
    report = build_report(session, analysis)
    matches = session.scalars(select(Match).where(Match.analysis_id == analysis.id)).all()
    set_aside = [
        MatchRead.model_validate(m)
        for m in matches
        if not m.excluded_by_user and not counts_toward_score(m.verdict, m.excluded_by_user)
    ]
    if not matches:
        return summary_snapshot("not_needed", report, llm)
    if llm is None:
        return summary_snapshot("unavailable", report, llm)
    try:
        summary = summarize_report(
            llm,
            report,
            text,
            set_aside,
            coverage_lines(snapshot),
            (snapshot.get("verification") or {}).get("explanation_language", "en"),
        )
    except LLMError:
        logger.warning("LLM unavailable for the report overview", exc_info=True)
        return summary_snapshot("unavailable", report, llm)
    return summary_snapshot("completed" if summary else "invalid", report, llm, summary)


def _count_documents(
    session: Session,
    column: InstrumentedAttribute[uuid.UUID],
    in_scope: ColumnElement[bool],
    *extra: ColumnElement[bool],
) -> int:
    """Repository documents in scope that have rows in an index."""
    return (
        session.scalar(
            select(func.count(func.distinct(column)))
            .join(Document, Document.id == column)
            .where(in_scope, *extra)
        )
        or 0
    )


class _Laps:
    """Wall-clock seconds per step of an analysis, so slow steps can be measured, not guessed."""

    def __init__(self) -> None:
        self.laps: dict[str, float] = {}
        self._last = time.perf_counter()

    def lap(self, name: str) -> None:
        now = time.perf_counter()
        self.laps[name] = round(self.laps.get(name, 0.0) + now - self._last, 3)
        self._last = now


def _progress(session: Session, analysis: Analysis, stage: str, progress: int) -> None:
    analysis.status = AnalysisStatus.RUNNING
    analysis.stage = stage
    analysis.progress = min(progress, 99)
    session.commit()


def _batches[T](items: Sequence[T]) -> Iterable[Sequence[T]]:
    for start in range(0, len(items), QUERY_BATCH):
        yield items[start : start + QUERY_BATCH]
