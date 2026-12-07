"""Shared FastAPI dependencies: database session, settings, current user and role checks."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_session
from app.core.security import InvalidTokenError, decode_access_token
from app.domain.enums import UserRole
from app.models.institution import Institution
from app.models.user import User

SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
_bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


def account_is_usable(session: Session, user: User) -> bool:
    """Active user, in an active institution (platform admins have none)."""
    if not user.is_active:
        return False
    if user.institution_id is None:
        return user.role is UserRole.PLATFORM_ADMIN
    institution = session.get(Institution, user.institution_id)
    return institution is not None and institution.is_active


def get_current_user(
    session: SessionDep,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise _UNAUTHORIZED
    try:
        claims = decode_access_token(
            credentials.credentials, settings.jwt_secret.get_secret_value()
        )
    except InvalidTokenError:
        raise _UNAUTHORIZED from None
    user = session.get(User, claims.user_id)
    if (
        user is None
        or not account_is_usable(session, user)
        or claims.version != user.token_version  # the password changed since
    ):
        raise _UNAUTHORIZED
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    """Institution admin."""
    if user.role is not UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admins only")
    return user


def require_platform_admin(user: CurrentUser) -> User:
    if user.role is not UserRole.PLATFORM_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Platform admins only")
    return user


def require_manager(user: CurrentUser) -> User:
    """Institution admins manage their institution; platform admins manage every institution."""
    if user.role not in (UserRole.ADMIN, UserRole.PLATFORM_ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admins only")
    return user


def require_member(user: CurrentUser) -> User:
    """Lecturers and institution admins: the people who work with documents."""
    if user.role is UserRole.PLATFORM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform admins do not work with documents",
        )
    return user


AdminUser = Annotated[User, Depends(require_admin)]
PlatformAdminUser = Annotated[User, Depends(require_platform_admin)]
ManagerUser = Annotated[User, Depends(require_manager)]
MemberUser = Annotated[User, Depends(require_member)]
