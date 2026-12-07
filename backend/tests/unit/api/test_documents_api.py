import uuid

from sqlalchemy.orm import Session, sessionmaker

from app.domain.enums import DocumentStatus, MimeType
from app.models.document import Document
from app.storage.local import LocalStorage
from app.workers.ingestion import run_ingestion
from tests.unit.ingestion.builders import make_docx, make_pdf, thesis_paragraphs

LECTURER = "mhadhiri@example.ac.tz"


def upload(client, headers, data: bytes, name: str = "tasnifu.pdf", **form):
    return client.post("/documents", files={"file": (name, data)}, data=form, headers=headers)


def test_upload_pdf_stores_file_and_queues_ingestion(
    client, make_user, login, queued, api_settings
) -> None:
    make_user(LECTURER)
    pdf = make_pdf([["Utafiti huu unachunguza kilimo cha mahindi katika mkoa wa Dodoma."]])
    response = upload(
        client, login(LECTURER), pdf, name="../../Tasnifu Yangu.pdf", title=" Kilimo "
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["title"] == "Kilimo"
    assert body["filename"] == "Tasnifu Yangu.pdf"
    assert body["mime_type"] == MimeType.PDF
    assert body["status"] == "uploaded"
    assert body["in_repository"] is False
    assert queued == [uuid.UUID(body["id"])]
    stored = LocalStorage(api_settings.storage_path).load(f"documents/{body['id']}.pdf")
    assert stored == pdf


def test_upload_docx_detected_by_content(client, make_user, login) -> None:
    make_user(LECTURER)
    response = upload(client, login(LECTURER), make_docx([("Normal", "Habari")]), name="x.pdf")
    assert response.status_code == 201
    assert response.json()["mime_type"] == MimeType.DOCX
    assert response.json()["filename"] == "x.pdf.docx"


def test_upload_rejects_other_types_empty_and_large_files(client, make_user, login) -> None:
    make_user(LECTURER)
    headers = login(LECTURER)
    assert upload(client, headers, b"MZ\x90\x00 not a pdf", name="a.pdf").status_code == 415
    assert upload(client, headers, b"", name="a.pdf").status_code == 422
    too_big = b"%PDF-" + b"0" * (1024 * 1024)
    assert upload(client, headers, too_big).status_code == 413


def test_users_only_see_their_own_documents(client, make_user, login) -> None:
    make_user(LECTURER)
    make_user("mwingine@example.ac.tz", institution="UDOM")
    make_user("admin@example.ac.tz", role="admin")
    mine = upload(client, login(LECTURER), make_pdf([["Maandishi ya mfano."]])).json()

    other = login("mwingine@example.ac.tz")
    assert client.get("/documents", headers=other).json() == []
    assert client.get(f"/documents/{mine['id']}", headers=other).status_code == 404

    admin = login("admin@example.ac.tz")  # same institution as the lecturer
    assert [d["id"] for d in client.get("/documents", headers=admin).json()] == [mine["id"]]
    assert client.get(f"/documents/{mine['id']}", headers=login(LECTURER)).status_code == 200


def test_text_sections_and_chunks_after_ingestion(
    client, make_user, login, db: sessionmaker[Session], api_settings
) -> None:
    make_user(LECTURER)
    headers = login(LECTURER)
    blocks = [("Normal", t) for t, _page, _heading in thesis_paragraphs()]
    doc_id = upload(client, headers, make_docx(blocks), name="t.docx").json()["id"]

    assert client.get(f"/documents/{doc_id}/chunks", headers=headers).status_code == 409

    with db() as session:
        run_ingestion(session, uuid.UUID(doc_id), api_settings, ocr=None)

    document = client.get(f"/documents/{doc_id}", headers=headers).json()
    assert document["status"] == "extracted"
    assert document["language"] == "mixed"
    text = client.get(f"/documents/{doc_id}/text", headers=headers).json()["text"]
    sections = client.get(f"/documents/{doc_id}/sections", headers=headers).json()
    assert {s["kind"] for s in sections} >= {"title_page", "toc", "body", "references"}
    page = client.get(f"/documents/{doc_id}/chunks?limit=2", headers=headers).json()
    assert page["total"] > 2
    assert len(page["items"]) == 2
    everything = client.get(f"/documents/{doc_id}/chunks?limit=500", headers=headers).json()
    for chunk in everything["items"]:
        assert text[chunk["start_char"] : chunk["end_char"]] == chunk["text"]
    assert any(c["exclusion_reason"] == "references" for c in everything["items"])


def test_ingestion_is_idempotent_and_reports_failures(
    client, make_user, login, db: sessionmaker[Session], api_settings
) -> None:
    make_user(LECTURER)
    headers = login(LECTURER)
    doc_id = uuid.UUID(upload(client, headers, make_pdf([["Utafiti wa kilimo."]])).json()["id"])
    with db() as session:
        run_ingestion(session, doc_id, api_settings, ocr=None)
        run_ingestion(session, doc_id, api_settings, ocr=None)
    total = client.get(f"/documents/{doc_id}/chunks", headers=headers).json()["total"]
    assert total == 1

    broken = upload(client, headers, b"%PDF-1.7 broken").json()["id"]
    with db() as session:
        run_ingestion(session, uuid.UUID(broken), api_settings, ocr=None)
        document = session.get(Document, uuid.UUID(broken))
        assert document is not None
        assert document.status is DocumentStatus.FAILED
        assert document.error == "The PDF file is damaged or not a PDF."


def test_unexpected_errors_get_a_generic_message(
    client, make_user, login, db: sessionmaker[Session], api_settings
) -> None:
    make_user(LECTURER)
    doc_id = uuid.UUID(upload(client, login(LECTURER), make_pdf([["Maandishi."]])).json()["id"])
    LocalStorage(api_settings.storage_path).delete(f"documents/{doc_id}.pdf")  # file vanished
    with db() as session:
        run_ingestion(session, doc_id, api_settings, ocr=None)
        document = session.get(Document, doc_id)
        assert document is not None
        assert document.status is DocumentStatus.FAILED
        assert document.error is not None
        assert "Errno" not in document.error
        assert "/" not in document.error
