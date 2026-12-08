import uuid

from sqlalchemy.orm import Session, sessionmaker

from app.models.analysis import Analysis
from app.workers.analysis import GENERIC_ERROR, run_analysis
from tests.unit.api.corpus import COPIED, OWN_TEXT, REFERENCE, REPOSITORY_TEXT, ingest, thesis
from tests.unit.api.library import category_id
from tests.unit.fakes import FakeEmbedder, FakeLLM

ADMIN = "admin@example.ac.tz"
LECTURER = "mhadhiri@example.ac.tz"


def add_repository_document(
    client, headers, db, settings, paragraphs=REPOSITORY_TEXT, category="Elimu"
) -> str:
    response = client.post(
        "/repository/documents",
        files={"file": ("zamani.docx", thesis(paragraphs))},
        data={"title": "Tasnifu ya Zamani", "category_id": category_id(client, headers, category)},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    ingest(db, settings, response.json()["id"])
    return response.json()["id"]


def submit(client, headers, db, settings, paragraphs) -> str:
    response = client.post(
        "/documents", files={"file": ("mpya.docx", thesis(paragraphs))}, headers=headers
    )
    ingest(db, settings, response.json()["id"])
    return response.json()["id"]


def analyse(client, headers, db: sessionmaker[Session], document_id: str) -> dict:
    response = client.post(f"/documents/{document_id}/analyses", headers=headers)
    assert response.status_code == 201, response.text
    with db() as session:
        run_analysis(session, uuid.UUID(response.json()["id"]), FakeEmbedder)
    return response.json()


def matches(client, headers, analysis_id: str) -> list[dict]:
    response = client.get(f"/analyses/{analysis_id}/matches?limit=500", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def test_copied_passage_is_found(
    client, make_user, login, db, api_settings, queued_analyses
) -> None:
    make_user(ADMIN, role="admin")
    make_user(LECTURER)
    source_id = add_repository_document(client, login(ADMIN), db, api_settings)
    headers = login(LECTURER)
    document_id = submit(client, headers, db, api_settings, [OWN_TEXT[0], COPIED, OWN_TEXT[1]])

    started = client.post(f"/documents/{document_id}/analyses", headers=headers)
    assert started.status_code == 201, started.text
    analysis = started.json()
    assert analysis["status"] == "queued"
    assert queued_analyses == [uuid.UUID(analysis["id"])]
    assert analysis["config_snapshot"]["exact"] == {
        "method": "winnowing",
        "shingle_size": 5,
        "min_match_words": 8,
        "winnow_window": 4,
        "scheme": "k5-m8-v1",
    }
    assert client.get(f"/analyses/{analysis['id']}/matches", headers=headers).status_code == 409

    with db() as session:
        run_analysis(session, uuid.UUID(analysis["id"]), FakeEmbedder)
    done = client.get(f"/analyses/{analysis['id']}", headers=headers).json()
    assert done["status"] == "completed"
    assert done["progress"] == 100
    assert done["completed_at"] is not None
    assert done["config_snapshot"]["repository_documents"] == 1

    found = matches(client, headers, analysis["id"])
    assert found
    chunks = client.get(f"/documents/{document_id}/chunks", headers=headers).json()["items"]
    chunk_text = {c["id"]: c["text"] for c in chunks}
    document_text = client.get(f"/documents/{document_id}/text", headers=headers).json()["text"]
    for match in found:
        assert match["source_type"] == "repository"
        assert match["source_ref"] == source_id
        assert match["source_title"] == "Tasnifu ya Zamani"
        assert match["match_type"] == "exact"
        assert match["verdict"] == "unverified"
        assert 0 < match["similarity"] <= 1
        assert COPIED in chunk_text[match["chunk_id"]]
        assert match["source_text"] == COPIED.rstrip(".")  # the copied words, not the chunk
        assert document_text[match["start_char"] : match["end_char"]] == COPIED.rstrip(".")

    llm = FakeLLM(provider=api_settings.llm_provider, model=api_settings.llm_model)
    with db() as session:  # re-running the job replaces matches
        run_analysis(session, uuid.UUID(analysis["id"]), FakeEmbedder, lambda: llm)
    assert len(matches(client, headers, analysis["id"])) == len(found)
    assert llm.calls_for("verify") == []  # exact copies are never sent to the LLM


def test_clean_document_and_cited_references_give_no_matches(
    client, make_user, login, db, api_settings
) -> None:
    make_user(ADMIN, role="admin")
    make_user(LECTURER)
    add_repository_document(client, login(ADMIN), db, api_settings)
    headers = login(LECTURER)
    # Same reference list as the repository document, but references are excluded.
    document_id = submit(client, headers, db, api_settings, OWN_TEXT)
    analysis = analyse(client, headers, db, document_id)
    assert matches(client, headers, analysis["id"]) == []
    assert REFERENCE  # shared by both documents


def test_a_repository_document_does_not_match_itself(
    client, make_user, login, db, api_settings
) -> None:
    make_user(ADMIN, role="admin")
    headers = login(ADMIN)
    source_id = add_repository_document(client, headers, db, api_settings)
    analysis = analyse(client, headers, db, source_id)
    assert matches(client, headers, analysis["id"]) == []


def test_repository_scope(client, make_user, login, db, api_settings) -> None:
    make_user("admin@udom.ac.tz", role="admin", institution="UDOM")
    make_user(LECTURER)  # UDSM
    add_repository_document(client, login("admin@udom.ac.tz"), db, api_settings)
    headers = login(LECTURER)
    document_id = submit(client, headers, db, api_settings, [COPIED, *OWN_TEXT])

    own_institution = analyse(client, headers, db, document_id)
    assert own_institution["config_snapshot"]["repository_scope"] == "institution"
    assert matches(client, headers, own_institution["id"]) == []

    started = client.post(f"/documents/{document_id}/analyses", headers=headers).json()
    with db() as session:
        analysis = session.get_one(Analysis, uuid.UUID(started["id"]))
        analysis.config_snapshot = {**analysis.config_snapshot, "repository_scope": "all"}
        session.commit()
        run_analysis(session, analysis.id, FakeEmbedder)
    assert matches(client, headers, started["id"])


def test_an_analysis_can_be_narrowed_to_library_categories(
    client, make_user, login, db, api_settings
) -> None:
    make_user(ADMIN, role="admin")
    make_user(LECTURER)
    admin = login(ADMIN)
    add_repository_document(client, admin, db, api_settings, category="Kilimo")
    elimu = category_id(client, admin, "Elimu")
    kilimo = category_id(client, admin, "Kilimo")
    headers = login(LECTURER)
    names = [c["name"] for c in client.get("/repository/categories", headers=headers).json()]
    assert names == ["Elimu", "Kilimo"]  # lecturers can read them to choose
    document_id = submit(client, headers, db, api_settings, [COPIED, *OWN_TEXT])

    def narrowed(ids: list[str]) -> dict:
        response = client.post(
            f"/documents/{document_id}/analyses", json={"category_ids": ids}, headers=headers
        )
        assert response.status_code == 201, response.text
        with db() as session:
            run_analysis(session, uuid.UUID(response.json()["id"]), FakeEmbedder)
        return client.get(f"/analyses/{response.json()['id']}", headers=headers).json()

    whole = analyse(client, headers, db, document_id)
    assert whole["config_snapshot"]["library_categories"] is None
    assert matches(client, headers, whole["id"])

    elimu_only = narrowed([elimu])
    assert elimu_only["config_snapshot"]["library_categories"] == [{"id": elimu, "name": "Elimu"}]
    assert elimu_only["config_snapshot"]["repository_documents"] == 0
    assert matches(client, headers, elimu_only["id"]) == []  # the copy is in Kilimo

    both = narrowed([kilimo, elimu, kilimo])
    assert [c["name"] for c in both["config_snapshot"]["library_categories"]] == [
        "Elimu",
        "Kilimo",
    ]
    assert matches(client, headers, both["id"])

    url = f"/documents/{document_id}/analyses"
    unknown = client.post(url, json={"category_ids": [str(uuid.uuid4())]}, headers=headers)
    assert unknown.status_code == 404
    empty = client.post(url, json={"category_ids": []}, headers=headers)
    assert empty.status_code == 422


def test_analysis_access_and_preconditions(client, make_user, login, db, api_settings) -> None:
    make_user(LECTURER)
    make_user("mwingine@example.ac.tz")
    headers = login(LECTURER)
    pending = client.post(
        "/documents", files={"file": ("a.docx", thesis(OWN_TEXT))}, headers=headers
    ).json()
    assert client.post(f"/documents/{pending['id']}/analyses", headers=headers).status_code == 409

    ingest(db, api_settings, pending["id"])
    analysis = analyse(client, headers, db, pending["id"])
    other = login("mwingine@example.ac.tz")
    assert client.get(f"/analyses/{analysis['id']}", headers=other).status_code == 404
    assert client.get(f"/analyses/{analysis['id']}/matches", headers=other).status_code == 404
    assert client.post(f"/documents/{pending['id']}/analyses", headers=other).status_code == 404
    assert client.get(f"/analyses/{uuid.uuid4()}", headers=headers).status_code == 404


def test_failures_get_a_generic_message(client, make_user, login, db, api_settings) -> None:
    make_user(LECTURER)
    headers = login(LECTURER)
    document_id = submit(client, headers, db, api_settings, OWN_TEXT)
    started = client.post(f"/documents/{document_id}/analyses", headers=headers).json()
    with db() as session:
        analysis = session.get_one(Analysis, uuid.UUID(started["id"]))
        analysis.config_snapshot = {}  # unusable snapshot
        session.commit()
        run_analysis(session, analysis.id, FakeEmbedder)
    failed = client.get(f"/analyses/{started['id']}", headers=headers).json()
    assert failed["status"] == "failed"
    assert failed["error"] == GENERIC_ERROR
