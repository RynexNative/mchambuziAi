"""Start an analysis of a document, follow its progress and read its matches.

Anyone who can see a document can analyse it. Analyses run as background jobs, never inside a
request (they take minutes). Completed analyses expose their matches and the scored report, which
the reviewer can adjust by excluding matches or whole sources.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.activity.record import record_activity
from app.api.deps import MemberUser, SessionDep, SettingsDep
from app.api.documents import Enqueue, VisibleDocument, require_extracted, visible_documents
from app.domain.enums import ActivityAction, AnalysisStatus
from app.models.analysis import Analysis
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.library_category import LibraryCategory
from app.models.match import Match
from app.reports.builder import build_report
from app.reports.export import export_pdf
from app.schemas.analysis import AnalysisRead, AnalysisStart
from app.schemas.match import MatchRead
from app.schemas.page import MatchPage
from app.schemas.report import Report
from app.schemas.review import MatchUpdate, SourceExclusion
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


def get_visible_analysis(session: SessionDep, user: MemberUser, analysis_id: uuid.UUID) -> Analysis:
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
    user: MemberUser,
    document: VisibleDocument,
    enqueue: AnalysisEnqueueDep,
    body: AnalysisStart | None = None,
) -> AnalysisRead:
    require_extracted(document)
    categories = _library_categories(session, document, body.category_ids if body else None)
    analysis = Analysis(
        document_id=document.id,
        status=AnalysisStatus.QUEUED,
        progress=0,
        config_snapshot={**config_snapshot(settings), "library_categories": categories},
    )
    session.add(analysis)
    session.flush()
    record_activity(
        session,
        user,
        ActivityAction.ANALYSIS_STARTED,
        target_type="analysis",
        target_id=analysis.id,
        institution_id=document.institution_id,
        details={
            "document_id": str(document.id),
            "title": document.title,
            **({"categories": [c["name"] for c in categories]} if categories else {}),
        },
    )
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


def _library_categories(
    session: Session, document: Document, category_ids: list[uuid.UUID] | None
) -> list[dict[str, str]] | None:
    """The categories an analysis is narrowed to, by name as they are now (kept in the snapshot,
    so a later rename does not change what the report says was compared). None: whole library."""
    if not category_ids:
        return None
    wanted = set(category_ids)
    found = session.scalars(
        select(LibraryCategory).where(
            LibraryCategory.id.in_(wanted),
            LibraryCategory.institution_id == document.institution_id,
        )
    ).all()
    if len(found) != len(wanted):  # unknown, or another institution's: 404 so ids do not leak
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    ordered = sorted(found, key=lambda c: (c.name.lower(), str(c.id)))
    return [{"id": str(c.id), "name": c.name} for c in ordered]


@router.get("/documents/{document_id}/analyses")
def list_document_analyses(session: SessionDep, document: VisibleDocument) -> list[AnalysisRead]:
    """Every analysis of one document, newest first."""
    analyses = session.scalars(
        select(Analysis)
        .where(Analysis.document_id == document.id)
        .order_by(Analysis.created_at.desc(), Analysis.id)
    )
    return [AnalysisRead.model_validate(a) for a in analyses]


@router.get("/analyses/{analysis_id}")
def get_analysis(analysis: VisibleAnalysis) -> AnalysisRead:
    return AnalysisRead.model_validate(analysis)


def get_completed_analysis(analysis: VisibleAnalysis) -> Analysis:
    """Matches and reports exist only once the analysis job has finished."""
    if analysis.status is not AnalysisStatus.COMPLETED:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Results are not available (status: {analysis.status.value})",
        )
    return analysis


CompletedAnalysis = Annotated[Analysis, Depends(get_completed_analysis)]


@router.get("/analyses/{analysis_id}/matches")
def list_matches(
    session: SessionDep,
    analysis: CompletedAnalysis,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> MatchPage:
    """Every match in document order, including those the report leaves out."""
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


@router.get("/analyses/{analysis_id}/report")
def get_report(session: SessionDep, analysis: CompletedAnalysis) -> Report:
    return build_report(session, analysis)


@router.get(
    "/analyses/{analysis_id}/report.pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
def get_report_pdf(session: SessionDep, user: MemberUser, analysis: CompletedAnalysis) -> Response:
    pdf, filename = export_pdf(session, analysis, datetime.now(UTC))
    record_activity(
        session, user, ActivityAction.REPORT_EXPORTED, target_type="analysis", target_id=analysis.id
    )
    session.commit()
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/analyses/{analysis_id}/matches/{match_id}")
def update_match(
    session: SessionDep,
    user: MemberUser,
    analysis: CompletedAnalysis,
    match_id: uuid.UUID,
    body: MatchUpdate,
) -> MatchRead:
    """Leave one match out of the score, or put it back."""
    match = session.scalar(
        select(Match).where(Match.id == match_id, Match.analysis_id == analysis.id)
    )
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Match not found")
    if match.excluded_by_user != body.excluded_by_user:
        match.excluded_by_user = body.excluded_by_user
        record_activity(
            session,
            user,
            ActivityAction.MATCH_EXCLUDED
            if body.excluded_by_user
            else ActivityAction.MATCH_INCLUDED,
            target_type="analysis",
            target_id=analysis.id,
            details={"match_id": str(match.id)},
        )
    session.commit()
    return MatchRead.model_validate(match)


@router.post("/analyses/{analysis_id}/exclude-source")
def exclude_source(
    session: SessionDep, user: MemberUser, analysis: CompletedAnalysis, body: SourceExclusion
) -> Report:
    """Exclude (or include again) every match from one source, then return the new report."""
    updated = session.execute(
        update(Match)
        .where(
            Match.analysis_id == analysis.id,
            Match.source_type == body.source_type,
            Match.source_ref == body.source_ref,
        )
        .values(excluded_by_user=body.excluded)
    )
    if not updated.rowcount:  # type: ignore[attr-defined]
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No matches from this source")
    title = session.scalar(
        select(Match.source_title)
        .where(
            Match.analysis_id == analysis.id,
            Match.source_type == body.source_type,
            Match.source_ref == body.source_ref,
            Match.source_title.is_not(None),
        )
        .limit(1)
    )
    record_activity(
        session,
        user,
        ActivityAction.SOURCE_EXCLUDED if body.excluded else ActivityAction.SOURCE_INCLUDED,
        target_type="analysis",
        target_id=analysis.id,
        details={
            "source_type": body.source_type.value,
            "source_ref": body.source_ref,
            "source_title": title,
        },
    )
    session.commit()
    return build_report(session, analysis)
