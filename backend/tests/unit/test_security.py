import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.domain.enums import UserRole

SECRET = "s" * 40


def test_password_round_trip() -> None:
    hashed = hash_password("nenosiri-refu-sana")
    assert hashed != "nenosiri-refu-sana"
    assert verify_password(hashed, "nenosiri-refu-sana")
    assert not verify_password(hashed, "nenosiri-jingine")


def test_unknown_user_never_verifies() -> None:
    assert not verify_password(None, "not-a-real-password")


def test_garbage_hash_does_not_raise() -> None:
    assert not verify_password("not-an-argon2-hash", "anything")


def test_token_round_trip() -> None:
    user_id = uuid.uuid4()
    token = create_access_token(user_id, UserRole.ADMIN, SECRET, 5, version=3)
    claims = decode_access_token(token, SECRET)
    assert claims.user_id == user_id
    assert claims.role is UserRole.ADMIN
    assert claims.version == 3


def test_token_without_version_is_rejected() -> None:
    import jwt

    now = datetime.now(UTC)
    payload = {
        "sub": str(uuid.uuid4()),
        "role": "lecturer",
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    with pytest.raises(InvalidTokenError):
        decode_access_token(jwt.encode(payload, SECRET, algorithm="HS256"), SECRET)


def test_expired_token_is_rejected() -> None:
    past = datetime.now(UTC) - timedelta(hours=2)
    token = create_access_token(uuid.uuid4(), UserRole.LECTURER, SECRET, 5, now=past)
    with pytest.raises(InvalidTokenError):
        decode_access_token(token, SECRET)


def test_token_signed_with_another_secret_is_rejected() -> None:
    token = create_access_token(uuid.uuid4(), UserRole.LECTURER, "x" * 40, 5)
    with pytest.raises(InvalidTokenError):
        decode_access_token(token, SECRET)


def test_short_secret_is_refused() -> None:
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        create_access_token(uuid.uuid4(), UserRole.LECTURER, "short", 5)
