"""Audit log and usage statistics (not part of the CLAUDE.md data contracts)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import NonNegativeInt

from app.domain.enums import ActivityAction, UserRole
from app.schemas.base import ContractModel


class ActivityRead(ContractModel):
    id: UUID
    created_at: datetime
    action: ActivityAction
    actor_id: UUID | None
    actor_email: str | None
    actor_name: str | None
    institution_id: UUID | None
    target_type: str | None
    target_id: UUID | None
    details: dict[str, Any]


class ActivityPage(ContractModel):
    total: NonNegativeInt
    offset: NonNegativeInt
    limit: NonNegativeInt
    items: list[ActivityRead]


class UsageTotals(ContractModel):
    users: NonNegativeInt
    active_users: NonNegativeInt
    documents: NonNegativeInt
    analyses: NonNegativeInt
    repository_documents: NonNegativeInt


class UserUsage(ContractModel):
    user_id: UUID
    email: str
    full_name: str | None
    role: UserRole
    is_active: bool
    documents: NonNegativeInt
    analyses: NonNegativeInt
    last_login_at: datetime | None


class MonthUsage(ContractModel):
    month: str  # "2026-12"
    documents: NonNegativeInt
    analyses: NonNegativeInt


class InstitutionStats(ContractModel):
    totals: UsageTotals
    users: list[UserUsage]  # most documents first
    months: list[MonthUsage]  # oldest first, months without activity included
