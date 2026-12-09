"""Usage statistics for one institution: totals, per person and per month."""

from __future__ import annotations

import uuid
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.domain.enums import DocumentPurpose
from app.models.analysis import Analysis
from app.models.document import Document
from app.models.user import User
from app.schemas.activity import InstitutionStats, MonthUsage, UsageTotals, UserUsage

# Checks only: a past thesis uploaded straight into the thesis library is not work checked.
# A check an admin later adds to the library still counts.
IS_CHECK = Document.purpose == DocumentPurpose.CHECK


def month_key(moment: datetime) -> str:
    return f"{moment.year:04d}-{moment.month:02d}"


def last_months(now: datetime, count: int) -> list[str]:
    """`count` month keys ending with the month of `now`, oldest first."""
    year, month = now.year, now.month
    keys = []
    for _ in range(count):
        keys.append(f"{year:04d}-{month:02d}")
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    return keys[::-1]


def month_start(key: str) -> datetime:
    year, month = key.split("-")
    return datetime(int(year), int(month), 1, tzinfo=UTC)


def count_by_month(moments: Iterable[datetime], keys: list[str]) -> Counter[str]:
    wanted = set(keys)
    return Counter(key for key in map(month_key, moments) if key in wanted)


def _count_documents(session: Session, *where: ColumnElement[bool]) -> int:
    return session.scalar(select(func.count()).select_from(Document).where(*where)) or 0


def totals(session: Session, institution_id: uuid.UUID) -> UsageTotals:
    in_institution = Document.institution_id == institution_id
    user_rows = session.execute(
        select(func.count(), func.count().filter(User.is_active)).where(
            User.institution_id == institution_id
        )
    ).one()
    analyses = session.scalar(
        select(func.count())
        .select_from(Analysis)
        .join(Document, Document.id == Analysis.document_id)
        .where(in_institution)
    )
    return UsageTotals(
        users=user_rows[0],
        active_users=user_rows[1],
        documents=_count_documents(session, in_institution, IS_CHECK),
        analyses=analyses or 0,
        repository_documents=_count_documents(
            session, in_institution, Document.in_repository.is_(True)
        ),
    )


def per_user(session: Session, institution_id: uuid.UUID) -> list[UserUsage]:
    """Everyone in the institution with their document and analysis counts, busiest first."""
    documents = (
        select(Document.uploaded_by, func.count().label("n"))
        .where(IS_CHECK)
        .group_by(Document.uploaded_by)
        .subquery()
    )
    analyses = (
        select(Document.uploaded_by, func.count().label("n"))
        .select_from(Analysis)
        .join(Document, Document.id == Analysis.document_id)
        .group_by(Document.uploaded_by)
        .subquery()
    )
    rows = session.execute(
        select(User, func.coalesce(documents.c.n, 0), func.coalesce(analyses.c.n, 0))
        .outerjoin(documents, documents.c.uploaded_by == User.id)
        .outerjoin(analyses, analyses.c.uploaded_by == User.id)
        .where(User.institution_id == institution_id)
    ).all()
    usage = [
        UserUsage(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
            documents=document_count,
            analyses=analysis_count,
            last_login_at=user.last_login_at,
        )
        for user, document_count, analysis_count in rows
    ]
    return sorted(usage, key=lambda u: (-u.documents, -u.analyses, u.email))


def per_month(
    session: Session, institution_id: uuid.UUID, now: datetime, months: int
) -> list[MonthUsage]:
    keys = last_months(now, months)
    since = month_start(keys[0])
    in_institution = Document.institution_id == institution_id
    uploads = session.scalars(
        select(Document.created_at).where(in_institution, IS_CHECK, Document.created_at >= since)
    )
    runs = session.scalars(
        select(Analysis.created_at)
        .join(Document, Document.id == Analysis.document_id)
        .where(in_institution, Analysis.created_at >= since)
    )
    documents, analyses = count_by_month(uploads, keys), count_by_month(runs, keys)
    return [MonthUsage(month=k, documents=documents[k], analyses=analyses[k]) for k in keys]


def institution_stats(
    session: Session, institution_id: uuid.UUID, now: datetime, months: int
) -> InstitutionStats:
    return InstitutionStats(
        totals=totals(session, institution_id),
        users=per_user(session, institution_id),
        months=per_month(session, institution_id, now, months),
    )
