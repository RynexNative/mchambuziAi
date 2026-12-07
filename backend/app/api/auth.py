"""Log in, read and change your own account, and create users (admins only)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.users import AccountError, add_user, set_password
from app.activity.record import record_activity
from app.api.deps import (
    CurrentUser,
    ManagerUser,
    SessionDep,
    SettingsDep,
    account_is_usable,
)
from app.core.config import Settings
from app.core.security import create_access_token, verify_password
from app.domain.enums import ActivityAction, UserRole
from app.models.institution import Institution
from app.models.user import User
from app.schemas.auth import LoginRequest, Me, PasswordChange, TokenResponse, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])

WRONG_CREDENTIALS = "Wrong email or password"
ACCOUNT_DISABLED = "This account is not active. Contact your administrator."


def issue_token(user: User, settings: Settings, now: datetime) -> TokenResponse:
    token = create_access_token(
        user.id,
        user.role,
        settings.jwt_secret.get_secret_value(),
        settings.jwt_expire_minutes,
        version=user.token_version,
        now=now,
    )
    return TokenResponse(access_token=token)


@router.post("/login")
def login(body: LoginRequest, session: SessionDep, settings: SettingsDep) -> TokenResponse:
    user = session.scalar(select(User).where(User.email == body.email))
    if not verify_password(user.password_hash if user else None, body.password) or user is None:
        if user is not None:  # unknown emails are not logged: the log is per institution
            record_activity(session, user, ActivityAction.LOGIN_FAILED)
            session.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, WRONG_CREDENTIALS)
    # Said only after a correct password, so it does not reveal which accounts exist.
    if not account_is_usable(session, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, ACCOUNT_DISABLED)
    now = datetime.now(UTC)
    user.last_login_at = now
    record_activity(session, user, ActivityAction.LOGIN)
    session.commit()
    return issue_token(user, settings, now)


@router.get("/me")
def me(session: SessionDep, user: CurrentUser) -> Me:
    institution = session.get(Institution, user.institution_id) if user.institution_id else None
    return Me.model_validate(
        {
            **UserRead.model_validate(user).model_dump(),
            "institution_name": institution.name if institution else None,
        }
    )


@router.post("/password")
def change_password(
    body: PasswordChange, session: SessionDep, settings: SettingsDep, user: CurrentUser
) -> TokenResponse:
    """Change your own password. Other sessions are logged out; this one gets a new token."""
    if not verify_password(user.password_hash, body.current_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The current password is wrong")
    now = datetime.now(UTC)
    set_password(user, body.new_password, now)
    record_activity(
        session, user, ActivityAction.PASSWORD_CHANGED, target_type="user", target_id=user.id
    )
    session.commit()
    return issue_token(user, settings, now)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: UserCreate, session: SessionDep, manager: ManagerUser) -> UserRead:
    """Create a user. Institution admins add people to their own institution; platform admins
    name the institution."""
    institution_id = target_institution(session, manager, body.institution_id)
    try:
        user = add_user(
            session,
            email=body.email,
            password=body.password,
            role=body.role,
            institution_id=institution_id,
            full_name=body.full_name,
        )
    except AccountError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    record_activity(
        session,
        manager,
        ActivityAction.USER_CREATED,
        target_type="user",
        target_id=user.id,
        institution_id=institution_id,
        details={"email": user.email, "role": user.role.value},
    )
    session.commit()
    return UserRead.model_validate(user)


def target_institution(session: Session, manager: User, requested: uuid.UUID | None) -> uuid.UUID:
    """The institution a new user joins."""
    if manager.role is UserRole.PLATFORM_ADMIN:
        if requested is None:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose the institution for this user"
            )
        if session.get(Institution, requested) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Institution not found")
        return requested
    if manager.institution_id is None or requested not in (None, manager.institution_id):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Admins can only add users to their institution"
        )
    return manager.institution_id
