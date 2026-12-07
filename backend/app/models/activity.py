"""Audit log: who did what, and when. Rows are only ever added."""

import uuid
from typing import Any

from sqlalchemy import JSON, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import ActivityAction
from app.models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin, enum_column_type


class ActivityEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "activity_events"
    __table_args__ = (
        Index("ix_activity_events_institution_created", "institution_id", "created_at"),
    )

    # Null when the actor is unknown (a failed login for an unknown email is not recorded at all).
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    institution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="SET NULL")
    )
    action: Mapped[ActivityAction] = mapped_column(enum_column_type(ActivityAction))
    target_type: Mapped[str | None] = mapped_column(String(40))  # "document", "user", ...
    target_id: Mapped[uuid.UUID | None]
    # Short, safe facts (title, changed fields). Never document text or passwords.
    details: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), default=dict
    )
