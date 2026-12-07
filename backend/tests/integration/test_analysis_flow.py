"""Repository upload + submission -> RQ workers -> exact matches in PostgreSQL.

`pytest -m integration`. Each run uses its own institution, so other data in the database
(with the default `REPOSITORY_SCOPE=institution`) never takes part.
"""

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
from app.models.document import Document
from app.models.fingerprint import ChunkFingerprint
from app.models.institution import Institution
from app.models.user import User
from app.workers.queue import ANALYSIS_QUEUE, INGESTION_QUEUE, get_queue, get_redis
from tests.unit.api.corpus import COPIED, OWN_TEXT, REPOSITORY_TEXT, thesis

pytestmark = pytest.mark.integration
PASSWORD = "nenosiri-la-majaribio"


@pytest.fixture
def emails(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[tuple[str, str]]:
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    get_settings.cache_clear()
    tag = uuid.uuid4().hex[:8]
    admin, lecturer = f"admin-{tag}@example.ac.tz", f"lecturer-{tag}@example.ac.tz"
    with get_session_factory()() as session:
        institution = Institution(name=f"Integration {tag}")
        session.add(institution)
        session.flush()
        for email, role in ((admin, UserRole.ADMIN), (lecturer, UserRole.LECTURER)):
            session.add(
                User(
                    email=email,
                    password_hash=hash_password(PASSWORD),
                    role=role,
                    institution_id=institution.id,
                )
            )
        session.commit()
    yield admin, lecturer
    with get_session_factory()() as session:
        session.execute(delete(Document).where(Document.institution_id == institution.id))
        session.execute(delete(User).where(User.institution_id == institution.id))
        session.execute(delete(Institution).where(Institution.id == institution.id))
        session.commit()
    get_settings.cache_clear()


def login(client: TestClient, email: str) -> dict[str, str]:
    token = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {token.json()['access_token']}"}


def work(queue_name: str) -> None:
    SimpleWorker([get_queue(queue_name)], connection=get_redis()).work(burst=True)


def test_copied_passage_is_detected_end_to_end(emails: tuple[str, str]) -> None:
    client = TestClient(create_app())
    admin, lecturer = (login(client, e) for e in emails)
    source = client.post(
        "/repository/documents",
        files={"file": ("zamani.docx", thesis(REPOSITORY_TEXT))},
        headers=admin,
    ).json()
    submission = client.post(
        "/documents",
        files={"file": ("mpya.docx", thesis([OWN_TEXT[0], COPIED, OWN_TEXT[2]]))},
        headers=lecturer,
    ).json()
    work(INGESTION_QUEUE)

    with get_session_factory()() as session:
        indexed = session.scalar(
            select(func.count())
            .select_from(ChunkFingerprint)
            .where(ChunkFingerprint.document_id == uuid.UUID(source["id"]))
        )
    assert indexed

    analysis = client.post(f"/documents/{submission['id']}/analyses", headers=lecturer)
    assert analysis.status_code == 201, analysis.text
    work(ANALYSIS_QUEUE)

    done = client.get(f"/analyses/{analysis.json()['id']}", headers=lecturer).json()
    assert done["status"] == "completed", done["error"]
    assert done["config_snapshot"]["repository_documents"] == 1
    page = client.get(f"/analyses/{done['id']}/matches", headers=lecturer).json()
    assert page["total"] >= 1
    assert {m["source_ref"] for m in page["items"]} == {source["id"]}
    assert all(COPIED in m["source_text"] for m in page["items"])
