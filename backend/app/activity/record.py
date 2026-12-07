"""Adds audit-log rows. The caller commits, so an action and its log entry are saved together."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.domain.enums import ActivityAction
from app.models.activity import ActivityEvent
from app.models.user import User

MAX_DETAIL_CHARS = 300  # details are short facts, never document text


def _short(value: object) -> object:
    if isinstance(value, str) and len(value) > MAX_DETAIL_CHARS:
        return value[: MAX_DETAIL_CHARS - 1] + "…"
    return value


def record_activity(
    session: Session,
    actor: User | None,
    action: ActivityAction,
    *,
    target_type: str | None = None,
    target_id: uuid.UUID | None = None,
    institution_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> ActivityEvent:
    """Log one action. `institution_id` defaults to the actor's institution."""
    event = ActivityEvent(
        actor_id=actor.id if actor else None,
        institution_id=institution_id or (actor.institution_id if actor else None),
        action=action,
        target_type=target_type,
        target_id=target_id,
        details={key: _short(value) for key, value in (details or {}).items()},
    )
    session.add(event)
    return event
