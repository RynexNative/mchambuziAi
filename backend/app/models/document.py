"""Uploaded document: a check, or a past thesis put straight into the thesis library."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import DocumentPurpose, DocumentStatus, Language, MimeType
from app.models.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin, enum_column_type


class Document(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        # A library document always has a category; a document outside the library has none.
        CheckConstraint(
            "(in_repository AND category_id IS NOT NULL) OR "
            "(NOT in_repository AND category_id IS NULL)",
            name="library_category",
        ),
    )

    title: Mapped[str] = mapped_column(String(500))
    filename: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[MimeType] = mapped_column(enum_column_type(MimeType))
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    institution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="SET NULL"), index=True
    )
    language: Mapped[Language | None] = mapped_column(enum_column_type(Language))
    # A check stays a check even when an admin later adds it to the thesis library.
    purpose: Mapped[DocumentPurpose] = mapped_column(
        enum_column_type(DocumentPurpose),
        default=DocumentPurpose.CHECK,
        server_default=DocumentPurpose.CHECK.value,
    )
    # Privacy rule: only an explicit admin action may set this to True. True = currently used
    # as a comparison source (the "thesis library" in the UI).
    in_repository: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Its group in the thesis library; set exactly while `in_repository` is True.
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("library_categories.id", ondelete="RESTRICT"), index=True
    )
    status: Mapped[DocumentStatus] = mapped_column(
        enum_column_type(DocumentStatus), default=DocumentStatus.UPLOADED
    )
    # Supporting columns (not in the CLAUDE.md contract, except `error` and `page_count` in the API)
    storage_key: Mapped[str] = mapped_column(String(255))
    extracted_text: Mapped[str | None] = mapped_column(
        Text, deferred=True
    )  # chunk offsets index this
    page_count: Mapped[int | None]
    ocr_page_count: Mapped[int] = mapped_column(default=0, server_default="0")
    error: Mapped[str | None] = mapped_column(String(500))  # why ingestion failed, safe to show
