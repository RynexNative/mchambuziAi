"""Upload -> Redis queue -> worker -> chunks in PostgreSQL. `pytest -m integration`."""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from rq import SimpleWorker
from sqlalchemy import delete, func, select

from app.core.config import get_settings
from app.core.db import get_session_factory
from app.core.security import hash_password
from app.domain.enums import UserRole
from app.main import create_app
from app.models.activity import ActivityEvent
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.institution import Institution
from app.models.user import User
from app.workers.queue import INGESTION_QUEUE, get_queue, get_redis
from tests.unit.ingestion.builders import make_docx, thesis_paragraphs

pytestmark = pytest.mark.integration
PASSWORD = "nenosiri-la-majaribio"


@pytest.fixture
def user_email(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[str]:
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    get_settings.cache_clear()
    email = f"integration-{uuid.uuid4().hex[:8]}@example.ac.tz"
    with get_session_factory()() as session:
        institution = Institution(name=f"Integration {email}")
        session.add(institution)
        session.flush()
        session.add(
            User(
                email=email,
                password_hash=hash_password(PASSWORD),
                role=UserRole.LECTURER,
                institution_id=institution.id,
            )
        )
        session.commit()
        institution_id = institution.id
    yield email
    with get_session_factory()() as session:
        user = session.scalar(select(User).where(User.email == email))
        if user is not None:
            session.execute(delete(Document).where(Document.uploaded_by == user.id))
            session.execute(delete(ActivityEvent).where(ActivityEvent.actor_id == user.id))
            session.delete(user)
        session.execute(delete(Institution).where(Institution.id == institution_id))
        session.commit()
    get_settings.cache_clear()


def test_upload_is_ingested_by_the_worker(user_email: str) -> None:
    client = TestClient(create_app())
    token = client.post("/auth/login", json={"email": user_email, "password": PASSWORD})
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    blocks = [("Normal", t) for t, _page, _heading in thesis_paragraphs()]
    response = client.post(
        "/documents", files={"file": ("tasnifu.docx", make_docx(blocks))}, headers=headers
    )
    assert response.status_code == 201, response.text
    document_id = uuid.UUID(response.json()["id"])

    queue = get_queue(INGESTION_QUEUE)
    SimpleWorker([queue], connection=get_redis()).work(burst=True)

    with get_session_factory()() as session:
        document = session.get(Document, document_id)
        assert document is not None
        assert document.status.value == "extracted", document.error
        chunks = session.scalar(
            select(func.count()).select_from(Chunk).where(Chunk.document_id == document_id)
        )
        assert chunks
    page = client.get(f"/documents/{document_id}/chunks", headers=headers).json()
    assert page["total"] == chunks
