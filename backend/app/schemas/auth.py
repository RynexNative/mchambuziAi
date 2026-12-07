"""Auth request/response schemas (not part of the CLAUDE.md data contracts)."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field

from app.domain.enums import UserRole
from app.schemas.base import ContractModel


def _normalise_email(value: str) -> str:
    value = value.strip().lower()
    local, _, domain = value.partition("@")
    if not local or "." not in domain or " " in value:
        raise ValueError("not a valid email address")
    return value


Email = Annotated[str, Field(max_length=320), AfterValidator(_normalise_email)]
MIN_PASSWORD_LENGTH = 10


class LoginRequest(BaseModel):
    email: Email
    password: str = Field(max_length=1024)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserCreate(BaseModel):
    email: Email
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=1024)
    role: UserRole = UserRole.LECTURER
    institution_id: UUID | None = None


class UserRead(ContractModel):
    id: UUID
    email: str
    role: UserRole
    institution_id: UUID | None
