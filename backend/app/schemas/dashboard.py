"""A signed-in person's own work at a glance (not part of the CLAUDE.md data contracts)."""

from datetime import datetime
from uuid import UUID

from pydantic import NonNegativeInt

from app.domain.enums import AnalysisStatus
from app.schemas.activity import MonthUsage
from app.schemas.base import ContractModel


class DashboardTotals(ContractModel):
    documents: NonNegativeInt  # my checks (not documents put straight into the thesis library)
    analyses: NonNegativeInt
    in_progress: NonNegativeInt  # analyses queued or running
    not_analysed: NonNegativeInt  # extracted documents with no analysis yet


class DashboardAnalysis(ContractModel):
    analysis_id: UUID
    document_id: UUID
    document_title: str
    status: AnalysisStatus
    progress: int
    stage: str | None
    created_at: datetime
    completed_at: datetime | None
    similarity_percent: float | None  # completed analyses only, with the reviewer's exclusions


class DashboardDocument(ContractModel):
    document_id: UUID
    title: str
    created_at: datetime


class Dashboard(ContractModel):
    totals: DashboardTotals
    in_progress: list[DashboardAnalysis]  # oldest first: the next to finish on top
    recent: list[DashboardAnalysis]  # finished (completed or failed), newest first
    not_analysed: list[DashboardDocument]  # newest first
    months: list[MonthUsage]  # oldest first, months without activity included
