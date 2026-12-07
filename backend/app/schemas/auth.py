"""Auth and account schemas (not part of the CLAUDE.md data contracts)."""

from datetime import datetime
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


def _clean_name(value: str | None) -> str | None:
    value = " ".join(value.split()) if value else None
    return value or None


Email = Annotated[str, Field(max_length=320), AfterValidator(_normalise_email)]
MIN_PASSWORD_LENGTH = 10
Password = Annotated[str, Field(min_length=MIN_PASSWORD_LENGTH, max_length=1024)]
FullName = Annotated[str | None, Field(max_length=200), AfterValidator(_clean_name)]
# Roles that can be given through the API. Platform admins are created with the CLI only.
AssignableRole = Literal[UserRole.LECTURER, UserRole.ADMIN]


class LoginRequest(BaseModel):
    email: Email
    password: str = Field(max_length=1024)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserCreate(BaseModel):
    email: Email
    password: Password
    full_name: FullName = None
    role: AssignableRole = UserRole.LECTURER
    institution_id: UUID | None = None  # required when a platform admin creates the user


class UserRead(ContractModel):
    id: UUID
    email: str
    full_name: str | None
    role: UserRole
    institution_id: UUID | None
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime


class Me(UserRead):
    institution_name: str | None


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=1024)
    new_password: Password


class UserUpdate(BaseModel):
    """Fields an admin may change. Omitted fields stay as they are."""

    full_name: FullName = None
    role: AssignableRole | None = None
    is_active: bool | None = None


class PasswordReset(BaseModel):
    new_password: Password


class UserPage(ContractModel):
    total: int
    offset: int
    limit: int
    items: list[UserRead]
