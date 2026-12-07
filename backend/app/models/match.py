"""A suspect chunk matched against a source passage."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import MatchType, SourceType, Verdict
from app.models.base import Base, UUIDPrimaryKeyMixin, enum_column_type


class Match(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "matches"
    __table_args__ = (
        CheckConstraint("similarity BETWEEN 0 AND 1", name="similarity_range"),
        CheckConstraint(
            "confidence IS NULL OR confidence BETWEEN 0 AND 1", name="confidence_range"
        ),
        CheckConstraint("start_char >= 0 AND end_char >= start_char", name="valid_span"),
    )

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), index=True
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), index=True
    )
    # Matched span in the submitted document's text (a passage may cover several chunks).
    start_char: Mapped[int]
    end_char: Mapped[int]
    source_type: Mapped[SourceType] = mapped_column(enum_column_type(SourceType))
    source_ref: Mapped[str] = mapped_column(String(2048))
    source_title: Mapped[str | None] = mapped_column(String(1000))
    source_text: Mapped[str] = mapped_column(Text)
    match_type: Mapped[MatchType] = mapped_column(enum_column_type(MatchType))
    similarity: Mapped[float]
    verdict: Mapped[Verdict] = mapped_column(enum_column_type(Verdict), default=Verdict.UNVERIFIED)
    confidence: Mapped[float | None]
    explanation: Mapped[str | None] = mapped_column(Text)
    excluded_by_user: Mapped[bool] = mapped_column(default=False)
