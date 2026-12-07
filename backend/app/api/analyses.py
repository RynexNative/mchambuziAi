"""Start an analysis of a document, follow its progress and read its matches.

Anyone who can see a document can analyse it. Analyses run as background jobs, never inside a
request (they take minutes once semantic matching arrives in Phase 3).
"""

from __future__ import annotations

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select

from app.api.deps import CurrentUser, SessionDep, SettingsDep
from app.api.documents import Enqueue, VisibleDocument, require_extracted, visible_documents
from app.domain.enums import AnalysisStatus
from app.models.analysis import Analysis
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.match import Match
from app.schemas.analysis import AnalysisRead
from app.schemas.match import MatchRead
from app.schemas.page import MatchPage
from app.workers.analysis import config_snapshot

logger = logging.getLogger(__name__)
router = APIRouter(tags=["analyses"])


def get_analysis_enqueuer(settings: SettingsDep) -> Enqueue:
    """Queue the analysis job. Tests replace this dependency."""
    from app.workers.queue import ANALYSIS_QUEUE, get_queue

    def enqueue(analysis_id: uuid.UUID) -> None:
        get_queue(ANALYSIS_QUEUE).enqueue(
            "app.workers.analysis.analyse_document",
            str(analysis_id),
            job_timeout=settings.analysis_timeout_seconds,
        )

    return enqueue


AnalysisEnqueueDep = Annotated[Enqueue, Depends(get_analysis_enqueuer)]


def get_visible_analysis(
    session: SessionDep, user: CurrentUser, analysis_id: uuid.UUID
) -> Analysis:
    analysis = session.scalar(
        select(Analysis)
        .join(Document, Document.id == Analysis.document_id)
        .where(Analysis.id == analysis_id, visible_documents(user))
    )
    if analysis is None:  # 404, not 403: ids of other people's analyses do not leak
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    return analysis


VisibleAnalysis = Annotated[Analysis, Depends(get_visible_analysis)]


@router.post("/documents/{document_id}/analyses", status_code=status.HTTP_201_CREATED)
def start_analysis(
    session: SessionDep,
    settings: SettingsDep,
    document: VisibleDocument,
    enqueue: AnalysisEnqueueDep,
) -> AnalysisRead:
    require_extracted(document)
    analysis = Analysis(
        document_id=document.id,
        status=AnalysisStatus.QUEUED,
        progress=0,
        config_snapshot=config_snapshot(settings),
    )
    session.add(analysis)
    session.commit()
    session.refresh(analysis)
    try:
        enqueue(analysis.id)
    except Exception:
        logger.exception("could not queue analysis %s", analysis.id)
        analysis.status = AnalysisStatus.FAILED
        analysis.error = "The analysis could not be queued. Try again later."
        session.commit()
    return AnalysisRead.model_validate(analysis)


@router.get("/analyses/{analysis_id}")
def get_analysis(analysis: VisibleAnalysis) -> AnalysisRead:
    return AnalysisRead.model_validate(analysis)


@router.get("/analyses/{analysis_id}/matches")
def list_matches(
    session: SessionDep,
    analysis: VisibleAnalysis,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> MatchPage:
    """Matches in document order. The scored report arrives in Phase 5."""
    if analysis.status is not AnalysisStatus.COMPLETED:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Matches are not available (status: {analysis.status.value})",
        )
    where = Match.analysis_id == analysis.id
    total = session.scalar(select(func.count()).select_from(Match).where(where)) or 0
    matches = session.scalars(
        select(Match)
        .join(Chunk, Chunk.id == Match.chunk_id)
        .where(where)
        .order_by(Chunk.start_char, Match.similarity.desc(), Match.id)
        .offset(offset)
        .limit(limit)
    )
    return MatchPage(
        total=total,
        offset=offset,
        limit=limit,
        items=[MatchRead.model_validate(m) for m in matches],
    )
