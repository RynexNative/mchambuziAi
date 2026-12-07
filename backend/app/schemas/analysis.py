"""Analysis contract."""

from datetime import datetime
from typing import Any
from uuid import UUID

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
