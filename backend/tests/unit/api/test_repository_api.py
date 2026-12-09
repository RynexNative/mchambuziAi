import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models.chunk import Chunk
from app.models.fingerprint import ChunkFingerprint
from tests.unit.api.corpus import OWN_TEXT, REPOSITORY_TEXT, ingest, thesis
from tests.unit.api.library import category_id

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
    form = {"category_id": category_id(client, headers)} if path.startswith("/repository") else {}
    return client.post(path, files={"file": (name, data)}, data=form, headers=headers)


def add(client, headers, document_id: str, category: str | None = None):
    body = {"category_id": category or category_id(client, headers)}
    return client.post(f"/repository/documents/{document_id}", json=body, headers=headers)


def test_lecturers_cannot_change_the_repository(client, make_user, login) -> None:
    make_user(LECTURER)
    headers = login(LECTURER)
    some_id = uuid.uuid4()
    body = {"category_id": str(some_id)}
    assert client.get("/repository/documents", headers=headers).status_code == 403
    files = {"file": ("t.docx", thesis(REPOSITORY_TEXT))}
    posted = client.post("/repository/documents", files=files, data=body, headers=headers)
    assert posted.status_code == 403
    path = f"/repository/documents/{some_id}"
    assert client.post(path, json=body, headers=headers).status_code == 403
    assert client.patch(path, json=body, headers=headers).status_code == 403
    assert client.delete(path, headers=headers).status_code == 403
    # Lecturers read the categories (to narrow an analysis) but cannot change them.
    assert client.get("/repository/categories", headers=headers).status_code == 200
    categories = "/repository/categories"
    assert client.post(categories, json={"name": "X"}, headers=headers).status_code == 403
    assert (
        client.patch(f"{categories}/{some_id}", json={"name": "Y"}, headers=headers).status_code
        == 403
    )
    assert client.delete(f"{categories}/{some_id}", headers=headers).status_code == 403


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

    added = add(client, admin, document["id"])
    assert added.status_code == 200, added.text
    assert added.json()["in_repository"] is True
    rows = fingerprint_rows(db, document["id"])
    assert rows > 0
    again = add(client, admin, document["id"])
    assert again.status_code == 200
    assert fingerprint_rows(db, document["id"]) == rows  # replaced, not duplicated

    removed = client.delete(f"/repository/documents/{document['id']}", headers=admin)
    assert removed.status_code == 204
    assert fingerprint_rows(db, document["id"]) == 0
    assert client.get("/repository/documents", headers=admin).json() == []
    still_there = client.get(f"/documents/{document['id']}", headers=login(LECTURER))
    assert still_there.json()["in_repository"] is False  # a check is kept, never deleted
    assert still_there.json()["purpose"] == "check"
    gone = client.delete(f"/repository/documents/{document['id']}", headers=admin)
    assert gone.status_code == 404


def test_add_rules(client, make_user, login, db, api_settings) -> None:
    make_user(LECTURER)
    make_user("mgeni@example.ac.tz", institution="UDOM")
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)

    other = upload(client, login("mgeni@example.ac.tz"), path="/documents").json()
    assert add(client, admin, other["id"]).status_code == 404

    broken = upload(client, login(LECTURER), path="/documents", data=b"%PDF-1.7 broken").json()
    ingest(db, api_settings, broken["id"])
    assert add(client, admin, broken["id"]).status_code == 409

    # Added before ingestion finished: the ingestion job indexes it.
    pending = upload(client, login(LECTURER), path="/documents", data=thesis(OWN_TEXT)).json()
    assert add(client, admin, pending["id"]).status_code == 200
    assert fingerprint_rows(db, pending["id"]) == 0
    ingest(db, api_settings, pending["id"])
    assert fingerprint_rows(db, pending["id"]) > 0


def test_library_uploads_are_not_checks(client, make_user, login, db, api_settings) -> None:
    """Documents, dashboards and usage statistics list checks only. A check an admin adds to
    the library stays a check; a thesis uploaded straight into the library never shows there."""
    make_user(LECTURER)
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)
    lecturer = login(LECTURER)
    past = upload(client, admin).json()
    assert past["purpose"] == "library"
    check = upload(client, lecturer, path="/documents").json()
    assert check["purpose"] == "check"
    ingest(db, api_settings, past["id"])
    ingest(db, api_settings, check["id"])
    assert add(client, admin, check["id"]).status_code == 200

    listed = client.get("/documents", headers=admin).json()
    assert [(d["id"], d["in_repository"]) for d in listed] == [(check["id"], True)]
    library = {d["id"] for d in client.get("/repository/documents", headers=admin).json()}
    assert library == {past["id"], check["id"]}
    stats = client.get("/stats", headers=admin).json()
    assert stats["totals"]["documents"] == 1
    assert stats["totals"]["repository_documents"] == 2
    assert client.get("/dashboard", headers=lecturer).json()["totals"]["documents"] == 1
    assert client.get("/dashboard", headers=admin).json()["totals"]["documents"] == 0
    # The library thesis itself can still be opened from the library page.
    assert client.get(f"/documents/{past['id']}", headers=admin).status_code == 200


def test_removing_a_library_upload_deletes_it(client, make_user, login, db, api_settings) -> None:
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)
    past = upload(client, admin).json()
    ingest(db, api_settings, past["id"])
    files = [p for p in api_settings.storage_path.rglob("*") if p.is_file()]
    assert len(files) == 1
    assert fingerprint_rows(db, past["id"]) > 0

    removed = client.delete(f"/repository/documents/{past['id']}", headers=admin)
    assert removed.status_code == 204
    assert client.get(f"/documents/{past['id']}", headers=admin).status_code == 404
    assert client.get("/repository/documents", headers=admin).json() == []
    assert fingerprint_rows(db, past["id"]) == 0
    assert not files[0].exists()
    events = client.get("/activity", params={"action": "repository_removed"}, headers=admin)
    assert events.json()["items"][0]["details"] == {"title": past["title"], "deleted": True}


def test_the_library_needs_a_category_first(client, make_user, login, db, api_settings) -> None:
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)
    assert client.get("/repository/categories", headers=admin).json() == []
    files = {"file": ("t.docx", thesis(REPOSITORY_TEXT))}
    some_id = str(uuid.uuid4())

    without = client.post("/repository/documents", files=files, headers=admin)
    assert without.status_code == 422  # the category is a required field
    none_yet = client.post(
        "/repository/documents", files=files, data={"category_id": some_id}, headers=admin
    )
    assert none_yet.status_code == 409
    assert none_yet.json()["detail"] == "Create a library category first."
    check = upload(client, admin, path="/documents").json()
    ingest(db, api_settings, check["id"])
    assert add(client, admin, check["id"], category=some_id).status_code == 409

    category = category_id(client, admin, "Elimu")
    unknown = client.post(
        "/repository/documents", files=files, data={"category_id": some_id}, headers=admin
    )
    assert unknown.status_code == 404
    placed = client.post(
        "/repository/documents", files=files, data={"category_id": category}, headers=admin
    )
    assert placed.status_code == 201, placed.text
    assert placed.json()["category_id"] == category


def test_categories_can_be_managed(client, make_user, login, db, api_settings) -> None:
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)
    created = client.post(
        "/repository/categories",
        json={"name": "  Sayansi   ya Jamii ", "description": "Kitivo cha Sayansi ya Jamii"},
        headers=admin,
    )
    assert created.status_code == 201, created.text
    social = created.json()
    assert (social["name"], social["document_count"]) == ("Sayansi ya Jamii", 0)
    same = client.post("/repository/categories", json={"name": "sayansi YA jamii"}, headers=admin)
    assert same.status_code == 409  # names are unique, ignoring case
    assert client.post(
        "/repository/categories", json={"name": "  "}, headers=admin
    ).status_code == (422)
    education = category_id(client, admin, "Elimu")

    past = upload(client, admin).json()  # goes into "Elimu" (the helper's default)
    ingest(db, api_settings, past["id"])
    listed = {
        c["name"]: c["document_count"]
        for c in client.get("/repository/categories", headers=admin).json()
    }
    assert listed == {"Elimu": 1, "Sayansi ya Jamii": 0}
    assert list(listed) == ["Elimu", "Sayansi ya Jamii"]  # by name

    in_use = client.delete(f"/repository/categories/{education}", headers=admin)
    assert in_use.status_code == 409
    moved = client.patch(
        f"/repository/documents/{past['id']}", json={"category_id": social["id"]}, headers=admin
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["category_id"] == social["id"]
    only_social = client.get(
        "/repository/documents", params={"category_id": social["id"]}, headers=admin
    ).json()
    assert [d["id"] for d in only_social] == [past["id"]]
    assert (
        client.get("/repository/documents", params={"category_id": education}, headers=admin).json()
        == []
    )

    renamed = client.patch(
        f"/repository/categories/{social['id']}",
        json={"name": "Sayansi za Jamii", "description": None},
        headers=admin,
    )
    assert renamed.status_code == 200, renamed.text
    assert (renamed.json()["name"], renamed.json()["description"]) == ("Sayansi za Jamii", None)
    assert renamed.json()["document_count"] == 1
    taken = client.patch(
        f"/repository/categories/{social['id']}", json={"name": "ELIMU"}, headers=admin
    )
    assert taken.status_code == 409
    assert client.delete(f"/repository/categories/{education}", headers=admin).status_code == 204

    actions = [e["action"] for e in client.get("/activity", headers=admin).json()["items"]]
    for action in ("category_created", "category_updated", "category_deleted", "repository_moved"):
        assert action in actions


def test_categories_belong_to_one_institution(client, make_user, login, db, api_settings) -> None:
    make_user(ADMIN, role="admin")
    make_user("admin@udom.ac.tz", role="admin", institution="UDOM")
    admin, other = login(ADMIN), login("admin@udom.ac.tz")
    theirs = category_id(client, other, "Elimu")
    category_id(client, admin, "Elimu")  # the same name in another institution is fine
    assert [c["name"] for c in client.get("/repository/categories", headers=admin).json()] == [
        "Elimu"
    ]
    past = upload(client, admin).json()
    files = {"file": ("t.docx", thesis(REPOSITORY_TEXT))}
    into_theirs = client.post(
        "/repository/documents", files=files, data={"category_id": theirs}, headers=admin
    )
    assert into_theirs.status_code == 404
    move = client.patch(
        f"/repository/documents/{past['id']}", json={"category_id": theirs}, headers=admin
    )
    assert move.status_code == 404
    path = f"/repository/categories/{theirs}"
    assert client.patch(path, json={"name": "X"}, headers=admin).status_code == 404
    assert client.delete(path, headers=admin).status_code == 404


def test_a_check_leaves_its_category_when_removed(
    client, make_user, login, db, api_settings
) -> None:
    make_user(LECTURER)
    make_user(ADMIN, role="admin")
    admin = login(ADMIN)
    check = upload(client, login(LECTURER), path="/documents").json()
    ingest(db, api_settings, check["id"])
    category = category_id(client, admin)
    assert add(client, admin, check["id"], category=category).json()["category_id"] == category
    assert client.delete(f"/repository/documents/{check['id']}", headers=admin).status_code == 204
    kept = client.get(f"/documents/{check['id']}", headers=admin).json()
    assert (kept["in_repository"], kept["category_id"]) == (False, None)
    # Now empty, the category can go.
    assert client.delete(f"/repository/categories/{category}", headers=admin).status_code == 204
