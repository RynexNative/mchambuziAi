"""One person's own work: what is running, recent reports and documents still to check."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ColumnElement, Select, exists, func, select
from sqlalchemy.orm import Session

from app.activity.stats import count_by_month, last_months, month_start
from app.domain.enums import AnalysisStatus, DocumentPurpose, DocumentStatus
from app.models.analysis import Analysis
from app.models.document import Document
from app.reports.builder import build_report
from app.schemas.activity import MonthUsage
from app.schemas.dashboard import (
    Dashboard,
    DashboardAnalysis,
    DashboardDocument,
    DashboardTotals,
)

LIST_LIMIT = 5
RUNNING = (AnalysisStatus.QUEUED, AnalysisStatus.RUNNING)
FINISHED = (AnalysisStatus.COMPLETED, AnalysisStatus.FAILED)


def _mine(user_id: uuid.UUID) -> ColumnElement[bool]:
    """Documents the person uploaded to check (thesis-library uploads are not checks)."""
    return (Document.uploaded_by == user_id) & (Document.purpose == DocumentPurpose.CHECK)


def _has_analysis() -> ColumnElement[bool]:
    return exists().where(Analysis.document_id == Document.id)


def _count(session: Session, statement: Select[int]) -> int:
    return session.scalar(statement) or 0


def totals(session: Session, user_id: uuid.UUID) -> DashboardTotals:
    mine = _mine(user_id)
    analyses = select(func.count()).select_from(Analysis).join(Document).where(mine)
    return DashboardTotals(
        documents=_count(session, select(func.count()).select_from(Document).where(mine)),
        analyses=_count(session, analyses),
        in_progress=_count(session, analyses.where(Analysis.status.in_(RUNNING))),
        not_analysed=_count(
            session,
            select(func.count())
            .select_from(Document)
            .where(mine, Document.status == DocumentStatus.EXTRACTED, ~_has_analysis()),
        ),
    )


def _row(session: Session, analysis: Analysis, title: str) -> DashboardAnalysis:
    similarity = None
    if analysis.status is AnalysisStatus.COMPLETED:
        similarity = build_report(session, analysis).similarity_percent
    return DashboardAnalysis(
        analysis_id=analysis.id,
        document_id=analysis.document_id,
        document_title=title,
        status=analysis.status,
        progress=analysis.progress,
        stage=analysis.stage,
        created_at=analysis.created_at,
        completed_at=analysis.completed_at,
        similarity_percent=similarity,
    )


def analyses(
    session: Session, user_id: uuid.UUID, statuses: tuple[AnalysisStatus, ...], newest_first: bool
) -> list[DashboardAnalysis]:
    order = Analysis.created_at.desc() if newest_first else Analysis.created_at
    rows = session.execute(
        select(Analysis, Document.title)
        .join(Document)
        .where(_mine(user_id), Analysis.status.in_(statuses))
        .order_by(order, Analysis.id)
        .limit(LIST_LIMIT)
    ).all()
    return [_row(session, analysis, title) for analysis, title in rows]


def not_analysed(session: Session, user_id: uuid.UUID) -> list[DashboardDocument]:
    documents = session.scalars(
        select(Document)
        .where(_mine(user_id), Document.status == DocumentStatus.EXTRACTED, ~_has_analysis())
        .order_by(Document.created_at.desc(), Document.id)
        .limit(LIST_LIMIT)
    )
    return [
        DashboardDocument(document_id=d.id, title=d.title, created_at=d.created_at)
        for d in documents
    ]


def per_month(session: Session, user_id: uuid.UUID, now: datetime, months: int) -> list[MonthUsage]:
    keys = last_months(now, months)
    since = month_start(keys[0])
    mine = _mine(user_id)
    uploads = session.scalars(select(Document.created_at).where(mine, Document.created_at >= since))
    runs = session.scalars(
        select(Analysis.created_at).join(Document).where(mine, Analysis.created_at >= since)
    )
    documents, runs_by_month = count_by_month(uploads, keys), count_by_month(runs, keys)
    return [MonthUsage(month=k, documents=documents[k], analyses=runs_by_month[k]) for k in keys]


def personal_dashboard(
    session: Session, user_id: uuid.UUID, now: datetime, months: int
) -> Dashboard:
    return Dashboard(
        totals=totals(session, user_id),
        in_progress=analyses(session, user_id, RUNNING, newest_first=False),
        recent=analyses(session, user_id, FINISHED, newest_first=True),
        not_analysed=not_analysed(session, user_id),
        months=per_month(session, user_id, now, months),
    )
