"""Audit log, usage statistics and each person's own dashboard.

Institution admins see everything that happened in their institution. Platform admins see only
account events (logins, users, institutions), never what was done with documents.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import ColumnElement, func, select, true

from app.activity.dashboard import personal_dashboard
from app.activity.stats import institution_stats
from app.api.deps import AdminUser, ManagerUser, MemberUser, SessionDep
from app.domain.enums import ACCOUNT_ACTIONS, ActivityAction, UserRole
from app.models.activity import ActivityEvent
from app.models.user import User
from app.schemas.activity import ActivityPage, ActivityRead, InstitutionStats
from app.schemas.dashboard import Dashboard

router = APIRouter(tags=["activity"])

MAX_STATS_MONTHS = 24


def visible_events(manager: User) -> ColumnElement[bool]:
    if manager.role is UserRole.PLATFORM_ADMIN:
        return ActivityEvent.action.in_(ACCOUNT_ACTIONS)
    return ActivityEvent.institution_id == manager.institution_id


def to_read(event: ActivityEvent, actor: User | None) -> ActivityRead:
    return ActivityRead(
        id=event.id,
        created_at=event.created_at,
        action=event.action,
        actor_id=event.actor_id,
        actor_email=actor.email if actor else None,
        actor_name=actor.full_name if actor else None,
        institution_id=event.institution_id,
        target_type=event.target_type,
        target_id=event.target_id,
        details=event.details or {},
    )


@router.get("/activity")
def list_activity(
    session: SessionDep,
    manager: ManagerUser,
    user_id: uuid.UUID | None = None,
    action: ActivityAction | None = None,
    institution_id: uuid.UUID | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> ActivityPage:
    """What happened, newest first. `user_id` is the person who acted."""
    filters = [
        visible_events(manager),
        ActivityEvent.actor_id == user_id if user_id else true(),
        ActivityEvent.action == action if action else true(),
        ActivityEvent.institution_id == institution_id if institution_id else true(),
        ActivityEvent.created_at >= since if since else true(),
        ActivityEvent.created_at < until if until else true(),
    ]
    total = session.scalar(select(func.count()).select_from(ActivityEvent).where(*filters)) or 0
    rows = session.execute(
        select(ActivityEvent, User)
        .outerjoin(User, User.id == ActivityEvent.actor_id)
        .where(*filters)
        .order_by(ActivityEvent.created_at.desc(), ActivityEvent.id)
        .offset(offset)
        .limit(limit)
    ).all()
    return ActivityPage(
        total=total,
        offset=offset,
        limit=limit,
        items=[to_read(event, actor) for event, actor in rows],
    )


@router.get("/stats")
def get_stats(
    session: SessionDep,
    admin: AdminUser,
    months: Annotated[int, Query(ge=1, le=MAX_STATS_MONTHS)] = 6,
) -> InstitutionStats:
    """Usage of the admin's institution: totals, each person's work, and the last months."""
    assert admin.institution_id is not None  # admins always belong to an institution
    return institution_stats(session, admin.institution_id, datetime.now(UTC), months)


@router.get("/dashboard")
def get_dashboard(
    session: SessionDep,
    user: MemberUser,
    months: Annotated[int, Query(ge=1, le=MAX_STATS_MONTHS)] = 6,
) -> Dashboard:
    """The signed-in person's own work: counts, analyses in progress, recent reports with their
    similarity, documents not analysed yet, and uploads/analyses per month."""
    return personal_dashboard(session, user.id, datetime.now(UTC), months)
