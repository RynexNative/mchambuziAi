"""Institutions, managed by platform admins: create one with its first admin, rename, suspend."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import Select, Subquery, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.accounts.users import AccountError, add_institution, add_user
from app.activity.record import record_activity
from app.api.deps import PlatformAdminUser, SessionDep
from app.domain.enums import ActivityAction, UserRole
from app.models.activity import ActivityEvent
from app.models.analysis import Analysis
from app.models.document import Document
from app.models.institution import Institution
from app.models.user import User
from app.schemas.auth import UserRead
from app.schemas.institution import (
    InstitutionCreate,
    InstitutionCreated,
    InstitutionSummary,
    InstitutionUpdate,
)

router = APIRouter(prefix="/platform/institutions", tags=["platform"])


def _per_institution(
    query: Select[Any], column: InstrumentedAttribute[uuid.UUID | None]
) -> Subquery:
    return query.add_columns(column.label("institution_id")).group_by(column).subquery()


def summaries(
    session: Session, institution_id: uuid.UUID | None = None
) -> list[InstitutionSummary]:
    """Each institution with its counts. Counts only, never document content."""
    users = _per_institution(select(func.count().label("n")), User.institution_id)
    documents = _per_institution(select(func.count().label("n")), Document.institution_id)
    analyses = _per_institution(
        select(func.count().label("n"))
        .select_from(Analysis)
        .join(Document, Document.id == Analysis.document_id),
        Document.institution_id,
    )
    last_activity = _per_institution(
        select(func.max(ActivityEvent.created_at).label("n")), ActivityEvent.institution_id
    )
    query = (
        select(
            Institution,
            func.coalesce(users.c.n, 0),
            func.coalesce(documents.c.n, 0),
            func.coalesce(analyses.c.n, 0),
            last_activity.c.n,
        )
        .outerjoin(users, users.c.institution_id == Institution.id)
        .outerjoin(documents, documents.c.institution_id == Institution.id)
        .outerjoin(analyses, analyses.c.institution_id == Institution.id)
        .outerjoin(last_activity, last_activity.c.institution_id == Institution.id)
        .order_by(Institution.name)
    )
    if institution_id is not None:
        query = query.where(Institution.id == institution_id)
    return [
        InstitutionSummary(
            id=institution.id,
            name=institution.name,
            is_active=institution.is_active,
            created_at=institution.created_at,
            users=user_count,
            documents=document_count,
            analyses=analysis_count,
            last_activity_at=last_at,
        )
        for institution, user_count, document_count, analysis_count, last_at in session.execute(
            query
        )
    ]


def summary(session: Session, institution_id: uuid.UUID) -> InstitutionSummary:
    found = summaries(session, institution_id)
    if not found:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Institution not found")
    return found[0]


@router.get("")
def list_institutions(session: SessionDep, _: PlatformAdminUser) -> list[InstitutionSummary]:
    return summaries(session)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_institution(
    body: InstitutionCreate, session: SessionDep, platform_admin: PlatformAdminUser
) -> InstitutionCreated:
    """Create an institution together with its first admin, who then adds everyone else."""
    try:
        institution = add_institution(session, body.name)
        admin = add_user(
            session,
            email=body.admin_email,
            password=body.admin_password,
            role=UserRole.ADMIN,
            institution_id=institution.id,
            full_name=body.admin_full_name,
        )
    except AccountError as exc:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    record_activity(
        session,
        platform_admin,
        ActivityAction.INSTITUTION_CREATED,
        target_type="institution",
        target_id=institution.id,
        institution_id=institution.id,
        details={"name": institution.name},
    )
    record_activity(
        session,
        platform_admin,
        ActivityAction.USER_CREATED,
        target_type="user",
        target_id=admin.id,
        institution_id=institution.id,
        details={"email": admin.email, "role": admin.role.value},
    )
    session.commit()
    return InstitutionCreated(
        institution=summary(session, institution.id), admin=UserRead.model_validate(admin)
    )


@router.patch("/{institution_id}")
def update_institution(
    institution_id: uuid.UUID,
    body: InstitutionUpdate,
    session: SessionDep,
    platform_admin: PlatformAdminUser,
) -> InstitutionSummary:
    """Rename, or suspend and restore. Suspending logs out everyone in the institution."""
    institution = session.get(Institution, institution_id)
    if institution is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Institution not found")
    changes: dict[str, Any] = {}
    if body.name is not None and body.name != institution.name:
        taken = session.scalar(
            select(Institution.id).where(
                func.lower(Institution.name) == body.name.lower(), Institution.id != institution.id
            )
        )
        if taken is not None:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "An institution with this name already exists"
            )
        changes["name"] = body.name
        institution.name = body.name
    if body.is_active is not None and body.is_active != institution.is_active:
        changes["is_active"] = body.is_active
        institution.is_active = body.is_active
    if changes:
        record_activity(
            session,
            platform_admin,
            ActivityAction.INSTITUTION_UPDATED,
            target_type="institution",
            target_id=institution.id,
            institution_id=institution.id,
            details=changes,
        )
        session.commit()
    return summary(session, institution.id)
