"""Analysis contract."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.domain.enums import AnalysisStatus
from app.schemas.base import ContractModel
from app.schemas.types import Progress


class AnalysisRead(ContractModel):
    id: UUID
    document_id: UUID
    status: AnalysisStatus
    progress: Progress
    stage: str | None  # e.g. "ingestion", "detection", "verification"
    config_snapshot: dict[str, Any]  # models, versions, thresholds used
    error: str | None
    created_at: datetime
    completed_at: datetime | None


class AnalysisStart(BaseModel):
    """Optional body of POST /documents/{id}/analyses.

    Without `category_ids` the document is compared with the whole thesis library. With them,
    only library documents in those categories are compared (ADR 0010).
    """

    category_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=100)
