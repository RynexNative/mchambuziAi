"""Password hashing (argon2) and JWT access tokens."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.domain.enums import UserRole

ALGORITHM = "HS256"
MIN_SECRET_LENGTH = 32
_hasher = PasswordHasher()
# Verified when the email is unknown, so a login takes the same time either way.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


class InvalidTokenError(Exception):
    """The token is missing, malformed, expired or signed with another key."""


@dataclass(frozen=True)
class TokenClaims:
    user_id: uuid.UUID
    role: UserRole
    version: int


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def create_access_token(
    user_id: uuid.UUID,
    role: UserRole,
    secret: str,
    expire_minutes: int,
    version: int = 0,
    now: datetime | None = None,
) -> str:
    _check_secret(secret)
    issued = now or datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "role": role.value,
        "ver": version,
        "iat": issued,
        "exp": issued + timedelta(minutes=expire_minutes),
    }
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def decode_access_token(token: str, secret: str) -> TokenClaims:
    _check_secret(secret)
    try:
        payload = jwt.decode(
            token, secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp", "iat", "ver"]}
        )
        return TokenClaims(
            user_id=uuid.UUID(payload["sub"]),
            role=UserRole(payload["role"]),
            version=int(payload["ver"]),
        )
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenError from exc


def _check_secret(secret: str) -> None:
    if len(secret) < MIN_SECRET_LENGTH:
        raise RuntimeError(f"JWT_SECRET must be at least {MIN_SECRET_LENGTH} characters")
