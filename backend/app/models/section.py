"""Structural section of a document (title page, body, references, ...)."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import SectionKind
from app.models.base import Base, UUIDPrimaryKeyMixin, enum_column_type


class Section(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "sections"
    __table_args__ = (
        CheckConstraint("start_char >= 0 AND end_char >= start_char", name="valid_span"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[SectionKind] = mapped_column(enum_column_type(SectionKind))
    start_char: Mapped[int]
    end_char: Mapped[int]
    excluded: Mapped[bool] = mapped_column(default=False)
