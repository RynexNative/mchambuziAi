"""POST /auth/login and POST /auth/register (admins create users in the MVP)."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import AdminUser, SessionDep, SettingsDep
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(body: LoginRequest, session: SessionDep, settings: SettingsDep) -> TokenResponse:
    user = session.scalar(select(User).where(User.email == body.email))
    if not verify_password(user.password_hash if user else None, body.password) or user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    token = create_access_token(
        user.id, user.role, settings.jwt_secret.get_secret_value(), settings.jwt_expire_minutes
    )
    return TokenResponse(access_token=token)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: UserCreate, session: SessionDep, admin: AdminUser) -> UserRead:
    """Admins create users in their own institution."""
    if admin.institution_id is not None and body.institution_id not in (None, admin.institution_id):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Admins can only add users to their institution"
        )
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        role=body.role,
        institution_id=body.institution_id or admin.institution_id,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A user with this email already exists"
        ) from None
    return UserRead.model_validate(user)
