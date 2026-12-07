import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models.chunk import Chunk
from app.models.fingerprint import ChunkFingerprint
from tests.unit.api.corpus import OWN_TEXT, REPOSITORY_TEXT, ingest, thesis

ADMIN = "admin@example.ac.tz"
LECTURER = "mhadhiri@example.ac.tz"


def fingerprint_rows(db: sessionmaker[Session], document_id: str) -> int:
    with db() as session:
        return (
            session.scalar(
                select(func.count())
                .select_from(ChunkFingerprint)
                .where(ChunkFingerprint.document_id == uuid.UUID(document_id))
            )
            or 0
        )


def upload(client, headers, path="/repository/documents", data=None, name="t.docx"):
    data = data if data is not None else thesis(REPOSITORY_TEXT)
    return client.post(path, files={"file": (name, data)}, headers=headers)


def test_lecturers_cannot_use_the_repository(client, make_user, login) -> None:
    make_user(LECTURER)
    headers = login(LECTURER)
    some_id = uuid.uuid4()
    assert client.get("/repository/documents", headers=headers).status_code == 403
    assert upload(client, headers).status_code == 403
    assert client.post(f"/repository/documents/{some_id}", headers=headers).status_code == 403
    assert client.delete(f"/repository/documents/{some_id}", headers=headers).status_code == 403


def test_upload_enters_repository_and_is_indexed_after_ingestion(
    client, make_user, login, queued, db, api_settings
) -> None:
    make_user(ADMIN, role="admin")
    headers = login(ADMIN)
    response = upload(client, headers)
    assert response.status_code == 201, response.text
    document = response.json()
    assert document["in_repository"] is True
    assert queued == [uuid.UUID(document["id"])]
    assert fingerprint_rows(db, document["id"]) == 0

    ingest(db, api_settings, document["id"])
    assert fingerprint_rows(db, document["id"]) > 0
    with db() as session:  # references are never indexed
        indexed = set(session.scalars(select(ChunkFingerprint.chunk_id)))
        excluded = set(session.scalars(select(Chunk.id).where(Chunk.excluded)))
    assert excluded
    assert not indexed & excluded

    listed = client.get("/repository/documents", headers=headers).json()
    assert [d["id"] for d in listed] == [document["id"]]


def test_plain_uploads_stay_out_even_for_admins(client, make_user, login, db, api_settings) -> None:
    make_user(ADMIN, role="admin")
    headers = login(ADMIN)
    document = upload(client, headers, path="/documents").json()
    ingest(db, api_settings, document["id"])
    assert client.get(f"/documents/{document['id']}", headers=headers).json()["in_repository"] is (
        False
    )
    assert fingerprint_rows(db, document["id"]) == 0
    assert client.get("/repository/documents", headers=headers).json() == []


def test_add_existing_document_then_remove_it(client, make_user, login, db, api_settings) -> None:
    make_user(LECTURER)
    make_user(ADMIN, role="admin")  # same institution as the lecturer
    document = upload(client, login(LECTURER), path="/documents").json()
    ingest(db, api_settings, document["id"])
    admin = login(ADMIN)

    added = client.post(f"/repository/documents/{document['id']}", headers=admin)
    assert added.status_code == 200, added.text
    assert added.json()["in_repository"] is True
    rows = fingerprint_rows(db, document["id"])
    assert rows > 0
    again = client.post(f"/repository/documents/{document['id']}", headers=admin)
    assert again.status_code == 200
    assert fingerprint_rows(db, document["id"]) == rows  # replaced, not duplicated

    removed = client.delete(f"/repository/documents/{document['id']}", headers=admin)
    assert removed.status_code == 204
    assert fingerprint_rows(db, document["id"]) == 0
    assert client.get("/repository/documents", headers=admin).json() == []
    still_there = client.get(f"/documents/{document['id']}", headers=login(LECTURER))
    assert still_there.json()["in_repository"] is False
    gone = client.delete(f"/repository/documents/{document['id']}", headers=admin)
    assert gone.status_code == 404


def test_add_rules(client, make_user, login, db, api_settings) -> None:
    make_user(LECTURER)
    make_user("mgeni@example.ac.tz", institution="UDOM")
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)

    other = upload(client, login("mgeni@example.ac.tz"), path="/documents").json()
    assert client.post(f"/repository/documents/{other['id']}", headers=admin).status_code == 404

    broken = upload(client, login(LECTURER), path="/documents", data=b"%PDF-1.7 broken").json()
    ingest(db, api_settings, broken["id"])
    assert client.post(f"/repository/documents/{broken['id']}", headers=admin).status_code == 409

    # Added before ingestion finished: the ingestion job indexes it.
    pending = upload(client, login(LECTURER), path="/documents", data=thesis(OWN_TEXT)).json()
    assert client.post(f"/repository/documents/{pending['id']}", headers=admin).status_code == 200
    assert fingerprint_rows(db, pending["id"]) == 0
    ingest(db, api_settings, pending["id"])
    assert fingerprint_rows(db, pending["id"]) > 0
