"""Document contract."""

from datetime import datetime
from uuid import UUID

from app.domain.enums import DocumentPurpose, DocumentStatus, Language, MimeType
from app.schemas.base import ContractModel


class DocumentRead(ContractModel):
    id: UUID
    title: str
    filename: str
    mime_type: MimeType
    uploaded_by: UUID
    institution_id: UUID | None
    language: Language | None
    purpose: DocumentPurpose  # check | library; fixed at upload
    in_repository: bool  # currently a comparison source (the thesis library)
    category_id: UUID | None  # its thesis-library category while in_repository
    status: DocumentStatus
    created_at: datetime
    # Ingestion details (added in Phase 1)
    page_count: int | None
    ocr_page_count: int
    error: str | None  # why ingestion failed; safe to show to the user
