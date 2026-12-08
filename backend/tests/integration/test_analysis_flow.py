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
from app.models.activity import ActivityEvent
from app.models.document import Document
from app.models.embedding import SentenceEmbedding
from app.models.fingerprint import ChunkFingerprint
from app.models.institution import Institution
from app.models.user import User
from app.workers import analysis as analysis_worker
from app.workers import embeddings as embedding_worker
from app.workers.queue import ANALYSIS_QUEUE, INGESTION_QUEUE, get_queue, get_redis
from tests.unit.api.corpus import COPIED, OWN_TEXT, REPOSITORY_TEXT, thesis
from tests.unit.api.library import category_id
from tests.unit.api.test_semantic_analysis import SAME_MEANING, SOURCE_EN, TRANSLATED_SW
from tests.unit.fakes import FakeEmbedder, FakeLLM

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
        session.execute(delete(ActivityEvent).where(ActivityEvent.institution_id == institution.id))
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


@pytest.fixture(autouse=True)
def fake_model(monkeypatch: pytest.MonkeyPatch) -> FakeEmbedder:
    """RQ's SimpleWorker runs jobs in this process, so the jobs pick up the fake model."""
    fake = FakeEmbedder(SAME_MEANING, model_name=get_settings().embedding_model)
    monkeypatch.setattr(analysis_worker, "get_embedder", lambda _settings: fake)
    monkeypatch.setattr(embedding_worker, "get_embedder", lambda _settings: fake)
    # No network in tests: no external sources, and an LLM that is "down" (matches stay
    # unverified, as on a server without an LLM).
    monkeypatch.setattr(analysis_worker, "build_sources", lambda _settings: [])
    settings = get_settings()
    down = FakeLLM(fail=True, provider=settings.llm_provider, model=settings.llm_model)
    monkeypatch.setattr(analysis_worker, "get_llm", lambda _settings: down)
    return fake


def test_copied_passage_is_detected_end_to_end(emails: tuple[str, str]) -> None:
    client = TestClient(create_app())
    admin, lecturer = (login(client, e) for e in emails)
    source = client.post(
        "/repository/documents",
        files={"file": ("zamani.docx", thesis(REPOSITORY_TEXT))},
        data={"category_id": category_id(client, admin)},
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
    assert all(COPIED.rstrip(".") in m["source_text"] for m in page["items"])


def test_translation_is_found_through_pgvector(emails: tuple[str, str]) -> None:
    client = TestClient(create_app())
    admin, lecturer = (login(client, e) for e in emails)
    source = client.post(
        "/repository/documents",
        files={"file": ("source.docx", thesis(SOURCE_EN))},
        data={"category_id": category_id(client, admin)},
        headers=admin,
    ).json()
    submission = client.post(
        "/documents",
        files={"file": ("mpya.docx", thesis([OWN_TEXT[0], *TRANSLATED_SW, OWN_TEXT[1]]))},
        headers=lecturer,
    ).json()
    work(INGESTION_QUEUE)  # ingestion, then the embedding job it queues for the repository doc

    with get_session_factory()() as session:
        embedded = session.scalar(
            select(func.count())
            .select_from(SentenceEmbedding)
            .where(SentenceEmbedding.document_id == uuid.UUID(source["id"]))
        )
    assert embedded == len(SOURCE_EN)

    analysis = client.post(f"/documents/{submission['id']}/analyses", headers=lecturer).json()
    work(ANALYSIS_QUEUE)
    done = client.get(f"/analyses/{analysis['id']}", headers=lecturer).json()
    assert done["status"] == "completed", done["error"]
    page = client.get(f"/analyses/{analysis['id']}/matches", headers=lecturer).json()
    assert [m["match_type"] for m in page["items"]] == ["translation"]
    # The two source sentences are separate paragraphs, merged into one passage across the break.
    assert page["items"][0]["source_text"].split() == " ".join(SOURCE_EN[:2]).split()


def test_external_cache_round_trip_in_postgres() -> None:
    from datetime import UTC, datetime

    from app.domain.enums import SourceType
    from app.models.external_cache import ExternalCache
    from app.sources.base import SourceRecord
    from app.sources.search import search_sources

    class OneWork:
        source_type = SourceType.CROSSREF
        calls = 0

        def search(self, query: str, limit: int) -> list[SourceRecord]:
            self.calls += 1
            return [SourceRecord(SourceType.CROSSREF, "10.1/pg", "Kichwa", None, "Muhtasari.")]

    source, query = OneWork(), f"integration {uuid.uuid4().hex}"
    with get_session_factory()() as session:
        for _ in range(2):
            found = search_sources(
                session,
                [source],
                [query],
                per_query=3,
                max_records=5,
                cache_days=1,
                now=datetime.now(UTC),
            )
            session.commit()
        assert source.calls == 1  # second search answered from the JSONB cache
        assert [r.title for r in found.records] == ["Kichwa"]
        session.execute(delete(ExternalCache).where(ExternalCache.query == query))
        session.commit()
