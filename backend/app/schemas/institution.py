"""Institution management by platform admins (not part of the CLAUDE.md data contracts)."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, NonNegativeInt

from app.schemas.auth import Email, FullName, Password, UserRead
from app.schemas.base import ContractModel


def _clean(value: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise ValueError("must not be empty")
    return value


InstitutionName = Annotated[str, Field(max_length=255), AfterValidator(_clean)]


class InstitutionCreate(BaseModel):
    """A new institution and its first admin, in one step."""

    name: InstitutionName
    admin_email: Email
    admin_password: Password
    admin_full_name: FullName = None


class InstitutionUpdate(BaseModel):
    name: InstitutionName | None = None
    is_active: bool | None = None


class InstitutionSummary(ContractModel):
    id: UUID
    name: str
    is_active: bool
    created_at: datetime
    users: NonNegativeInt
    documents: NonNegativeInt
    analyses: NonNegativeInt
    last_activity_at: datetime | None


class InstitutionCreated(ContractModel):
    institution: InstitutionSummary
    admin: UserRead
