"""Account rules shared by the API and the CLI. Nothing here commits; the caller does."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.domain.enums import UserRole
from app.models.institution import Institution
from app.models.user import User


class AccountError(Exception):
    """A request that breaks an account rule. The message is safe to show."""


class EmailTakenError(AccountError):
    def __init__(self) -> None:
        super().__init__("A user with this email already exists")


class InstitutionNameTakenError(AccountError):
    def __init__(self) -> None:
        super().__init__("An institution with this name already exists")


def add_user(
    session: Session,
    *,
    email: str,
    password: str,
    role: UserRole,
    institution_id: uuid.UUID | None,
    full_name: str | None = None,
) -> User:
    """Insert a user (validated input expected). Raises EmailTakenError."""
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise EmailTakenError
    user = User(
        email=email,
        password_hash=hash_password(password),
        role=role,
        institution_id=institution_id,
        full_name=full_name,
    )
    session.add(user)
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError:  # a concurrent insert won the race
        raise EmailTakenError from None
    return user


def add_institution(session: Session, name: str) -> Institution:
    """Insert an institution. Raises InstitutionNameTakenError."""
    taken = session.scalar(
        select(Institution.id).where(func.lower(Institution.name) == name.lower())
    )
    if taken is not None:
        raise InstitutionNameTakenError
    institution = Institution(name=name)
    session.add(institution)
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError:
        raise InstitutionNameTakenError from None
    return institution


def set_password(user: User, password: str, now: datetime) -> None:
    """Change the password. Every token issued so far stops working."""
    user.password_hash = hash_password(password)
    user.password_changed_at = now
    user.token_version += 1


def can_manage(manager: User, target: User) -> bool:
    """Institution admins manage their own institution's people; platform admins manage the
    people of every institution. Nobody manages platform admins through the API."""
    if target.role is UserRole.PLATFORM_ADMIN:
        return False
    if manager.role is UserRole.PLATFORM_ADMIN:
        return True
    return manager.role is UserRole.ADMIN and manager.institution_id == target.institution_id


def other_active_admins(session: Session, user: User) -> int:
    """Active admins in the user's institution, not counting the user."""
    return (
        session.scalar(
            select(func.count())
            .select_from(User)
            .where(
                User.institution_id == user.institution_id,
                User.role == UserRole.ADMIN,
                User.is_active,
                User.id != user.id,
            )
        )
        or 0
    )
