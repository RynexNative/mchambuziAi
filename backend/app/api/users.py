"""Manage people: list, edit, deactivate and reset passwords.

Institution admins see their own institution. Platform admins see every institution's people
(account data only; documents stay private to the institution).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import ColumnElement, func, or_, select, true

from app.accounts.users import can_manage, other_active_admins, set_password
from app.activity.record import record_activity
from app.api.deps import ManagerUser, SessionDep
from app.domain.enums import ActivityAction, UserRole
from app.models.user import User
from app.schemas.auth import PasswordReset, UserPage, UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])

MAX_SEARCH_LENGTH = 100


def visible_users(manager: User) -> ColumnElement[bool]:
    if manager.role is UserRole.PLATFORM_ADMIN:
        return User.role != UserRole.PLATFORM_ADMIN
    return User.institution_id == manager.institution_id


def search_users(text: str) -> ColumnElement[bool]:
    pattern = f"%{text.strip().lower()}%"
    return or_(func.lower(User.email).like(pattern), func.lower(User.full_name).like(pattern))


def get_managed_user(session: SessionDep, manager: ManagerUser, user_id: uuid.UUID) -> User:
    user = session.get(User, user_id)
    if user is None or not can_manage(manager, user):  # 404: ids of others do not leak
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return user


ManagedUser = Annotated[User, Depends(get_managed_user)]


@router.get("")
def list_users(
    session: SessionDep,
    manager: ManagerUser,
    institution_id: uuid.UUID | None = None,
    role: UserRole | None = None,
    is_active: bool | None = None,
    q: Annotated[str | None, Query(max_length=MAX_SEARCH_LENGTH)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> UserPage:
    """People, newest first. `institution_id` narrows a platform admin's list."""
    filters = [
        visible_users(manager),
        User.institution_id == institution_id if institution_id else true(),
        User.role == role if role else true(),
        User.is_active == is_active if is_active is not None else true(),
        search_users(q) if q and q.strip() else true(),
    ]
    total = session.scalar(select(func.count()).select_from(User).where(*filters)) or 0
    users = session.scalars(
        select(User)
        .where(*filters)
        .order_by(User.created_at.desc(), User.id)
        .offset(offset)
        .limit(limit)
    )
    return UserPage(
        total=total, offset=offset, limit=limit, items=[UserRead.model_validate(u) for u in users]
    )


@router.get("/{user_id}")
def get_user(user: ManagedUser) -> UserRead:
    return UserRead.model_validate(user)


def check_update(session: SessionDep, manager: User, user: User, body: UserUpdate) -> None:
    """Admins cannot lock themselves out, and an institution keeps at least one active admin."""
    demoted = body.role is not None and body.role is not UserRole.ADMIN
    deactivated = body.is_active is False
    if user.id == manager.id and (demoted or deactivated):
        raise HTTPException(status.HTTP_409_CONFLICT, "You cannot remove your own admin access")
    if (
        user.role is UserRole.ADMIN
        and user.is_active
        and (demoted or deactivated)
        and other_active_admins(session, user) == 0
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT, "The institution must keep at least one active admin"
        )


@router.patch("/{user_id}")
def update_user(
    session: SessionDep, manager: ManagerUser, user: ManagedUser, body: UserUpdate
) -> UserRead:
    """Change name, role or active state. Deactivated users are logged out at once."""
    check_update(session, manager, user, body)
    changes = body.model_dump(exclude_unset=True)
    if "full_name" in changes:
        user.full_name = body.full_name
    if body.role is not None:
        user.role = body.role
    if body.is_active is not None:
        user.is_active = body.is_active
    record_activity(
        session,
        manager,
        ActivityAction.USER_UPDATED,
        target_type="user",
        target_id=user.id,
        institution_id=user.institution_id,
        details={key: str(value) for key, value in changes.items() if key != "full_name"}
        | ({"full_name": "changed"} if "full_name" in changes else {}),
    )
    session.commit()
    return UserRead.model_validate(user)


@router.post("/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(
    session: SessionDep, manager: ManagerUser, user: ManagedUser, body: PasswordReset
) -> None:
    """Set a new password for someone who forgot theirs. Their sessions end."""
    set_password(user, body.new_password, datetime.now(UTC))
    record_activity(
        session,
        manager,
        ActivityAction.USER_PASSWORD_RESET,
        target_type="user",
        target_id=user.id,
        institution_id=user.institution_id,
        details={"email": user.email},
    )
    session.commit()
