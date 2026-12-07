"""API tests run against in-memory SQLite, a temporary storage folder and a fake queue."""

import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.analyses import get_analysis_enqueuer
from app.api.documents import get_ingestion_enqueuer
from app.api.repository import get_embedding_enqueuer
from app.core.config import Settings, get_settings
from app.core.db import get_session
from app.core.security import hash_password
from app.domain.enums import UserRole
from app.main import create_app
from app.models import Base
from app.models.institution import Institution
from app.models.user import User
from tests.conftest import build_settings

PASSWORD = "nenosiri-salama-123"


@pytest.fixture
def api_settings(tmp_path: Path) -> Settings:
    return build_settings(jwt_secret="t" * 48, storage_path=tmp_path / "uploads", max_upload_mb=1)


@pytest.fixture
def db() -> Iterator[sessionmaker[Session]]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def queued() -> list[uuid.UUID]:
    return []


@pytest.fixture
def queued_analyses() -> list[uuid.UUID]:
    return []


@pytest.fixture
def queued_embeddings() -> list[uuid.UUID]:
    return []


@pytest.fixture
def client(
    api_settings: Settings,
    db: sessionmaker[Session],
    queued: list[uuid.UUID],
    queued_analyses: list[uuid.UUID],
    queued_embeddings: list[uuid.UUID],
) -> TestClient:
    app = create_app(api_settings)

    def session() -> Iterator[Session]:
        with db() as s:
            yield s

    app.dependency_overrides[get_settings] = lambda: api_settings
    app.dependency_overrides[get_session] = session
    app.dependency_overrides[get_ingestion_enqueuer] = lambda: queued.append
    app.dependency_overrides[get_analysis_enqueuer] = lambda: queued_analyses.append
    app.dependency_overrides[get_embedding_enqueuer] = lambda: queued_embeddings.append
    return TestClient(app)


@pytest.fixture
def make_user(db: sessionmaker[Session]) -> Callable[..., User]:
    def make(
        email: str, role: UserRole = UserRole.LECTURER, institution: str | None = "UDSM"
    ) -> User:
        with db() as s:
            institution_id = None
            if institution:
                found = s.query(Institution).filter_by(name=institution).one_or_none()
                found = found or Institution(name=institution)
                s.add(found)
                s.flush()
                institution_id = found.id
            user = User(
                email=email,
                password_hash=hash_password(PASSWORD),
                role=role,
                institution_id=institution_id,
            )
            s.add(user)
            s.commit()
            return user

    return make


@pytest.fixture
def login(client: TestClient) -> Callable[[str], dict[str, str]]:
    def do(email: str) -> dict[str, str]:
        response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return do
