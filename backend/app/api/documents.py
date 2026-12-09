"""Upload documents and read what ingestion found (text, sections, chunks)."""

from __future__ import annotations

import io
import logging
import re
import unicodedata
import uuid
import zipfile
from collections.abc import Callable
from pathlib import PurePath
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import ColumnElement, false, func, or_, select, true
from sqlalchemy.orm import Session

from app.activity.record import record_activity
from app.api.deps import MemberUser, SessionDep, SettingsDep
from app.core.config import Settings
from app.domain.enums import ActivityAction, DocumentPurpose, DocumentStatus, MimeType, UserRole
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.section import Section
from app.models.user import User
from app.schemas.chunk import ChunkRead
from app.schemas.document import DocumentRead
from app.schemas.page import ChunkPage, DocumentText
from app.schemas.section import SectionRead
from app.storage import get_storage
from app.storage.base import Storage, document_key

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])

EXTENSIONS = {MimeType.PDF: ".pdf", MimeType.DOCX: ".docx"}
MAX_TITLE_LENGTH = 500
MAX_FILENAME_LENGTH = 255
READ_BLOCK = 1024 * 1024
_UNSAFE_FILENAME = re.compile(r"[^\w.\- ()]+")

Enqueue = Callable[[uuid.UUID], None]


def get_document_storage(settings: SettingsDep) -> Storage:
    return get_storage(settings)


def get_ingestion_enqueuer(settings: SettingsDep) -> Enqueue:
    """Queue the ingestion job. Tests replace this dependency."""
    from app.workers.queue import INGESTION_QUEUE, get_queue

    def enqueue(document_id: uuid.UUID) -> None:
        get_queue(INGESTION_QUEUE).enqueue(
            "app.workers.ingestion.ingest_document",
            str(document_id),
            job_timeout=settings.ingestion_timeout_seconds,
        )

    return enqueue


StorageDep = Annotated[Storage, Depends(get_document_storage)]
EnqueueDep = Annotated[Enqueue, Depends(get_ingestion_enqueuer)]


# --- Helpers ---------------------------------------------------------------------------------


def detect_mime_type(data: bytes) -> MimeType | None:
    """Decide by content, never by the client's filename or Content-Type."""
    if data.startswith(b"%PDF-"):
        return MimeType.PDF
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                if "word/document.xml" in archive.namelist():
                    return MimeType.DOCX
        except zipfile.BadZipFile:
            return None
    return None


def safe_filename(raw: str | None, mime: MimeType) -> str:
    """Display name only: storage keys never use it."""
    name = PurePath((raw or "").replace("\\", "/")).name
    name = unicodedata.normalize("NFC", name)
    name = _UNSAFE_FILENAME.sub("_", name).strip(" ._") or "document"
    extension = EXTENSIONS[mime]
    if not name.lower().endswith(extension):
        name += extension
    return name[-MAX_FILENAME_LENGTH:]


def read_limited(upload: UploadFile, max_bytes: int) -> bytes:
    data = bytearray()
    while block := upload.file.read(READ_BLOCK):
        data.extend(block)
        if len(data) > max_bytes:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE,
                f"The file is larger than {max_bytes // (1024 * 1024)} MB.",
            )
    return bytes(data)


def visible_documents(user: User) -> ColumnElement[bool]:
    """Lecturers see their own uploads; admins also see their institution's. Platform admins
    run the service and see no documents (student work stays inside the institution)."""
    if user.role is UserRole.PLATFORM_ADMIN:
        return false()
    if user.role is UserRole.ADMIN:
        return or_(Document.uploaded_by == user.id, Document.institution_id == user.institution_id)
    return Document.uploaded_by == user.id


def get_visible_document(session: SessionDep, user: MemberUser, document_id: uuid.UUID) -> Document:
    document = session.scalar(
        select(Document).where(Document.id == document_id, visible_documents(user))
    )
    if document is None:  # 404 rather than 403, so ids of other people's documents do not leak
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return document


VisibleDocument = Annotated[Document, Depends(get_visible_document)]


def require_extracted(document: Document) -> None:
    if document.status is not DocumentStatus.EXTRACTED:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Text is not available (status: {document.status.value})"
        )


# --- Endpoints -------------------------------------------------------------------------------


def store_upload(
    session: Session,
    settings: Settings,
    user: User,
    storage: Storage,
    enqueue: Enqueue,
    file: UploadFile,
    title: str | None,
    *,
    in_repository: bool,
    category_id: uuid.UUID | None = None,
) -> Document:
    """Validate and save an upload, then queue its ingestion. Shared with the repository API."""
    data = read_limited(file, settings.max_upload_mb * 1024 * 1024)
    if not data:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The file is empty.")
    mime = detect_mime_type(data)
    if mime is None:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF and DOCX files are accepted."
        )
    filename = safe_filename(file.filename, mime)
    document_id = uuid.uuid4()
    key = document_key(document_id, EXTENSIONS[mime])
    storage.save(key, data)
    document = Document(
        id=document_id,
        title=(title or "").strip() or PurePath(filename).stem,
        filename=filename,
        mime_type=mime,
        uploaded_by=user.id,
        institution_id=user.institution_id,
        in_repository=in_repository,  # privacy rule: True only through the admin repository API
        purpose=DocumentPurpose.LIBRARY if in_repository else DocumentPurpose.CHECK,
        category_id=category_id,  # required in the library, absent outside it
        status=DocumentStatus.UPLOADED,
        storage_key=key,
    )
    session.add(document)
    record_activity(
        session,
        user,
        ActivityAction.REPOSITORY_ADDED if in_repository else ActivityAction.DOCUMENT_UPLOADED,
        target_type="document",
        target_id=document_id,
        details={"title": document.title},
    )
    try:
        session.commit()
    except Exception:
        session.rollback()
        storage.delete(key)
        raise
    session.refresh(document)
    try:
        enqueue(document.id)
    except Exception:
        logger.exception("could not queue ingestion for document %s", document.id)
        document.status = DocumentStatus.FAILED
        document.error = "The document was saved but could not be queued. Try again later."
        session.commit()
    return document


@router.post("", status_code=status.HTTP_201_CREATED)
def upload_document(
    session: SessionDep,
    settings: SettingsDep,
    user: MemberUser,
    storage: StorageDep,
    enqueue: EnqueueDep,
    file: Annotated[UploadFile, File(description="PDF or DOCX")],
    title: Annotated[str | None, Form(max_length=MAX_TITLE_LENGTH)] = None,
) -> DocumentRead:
    """Upload a document to check. It never enters the comparison repository."""
    document = store_upload(
        session, settings, user, storage, enqueue, file, title, in_repository=False
    )
    return DocumentRead.model_validate(document)


@router.get("")
def list_documents(
    session: SessionDep,
    user: MemberUser,
    uploaded_by: uuid.UUID | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[DocumentRead]:
    """Checks, newest first (thesis-library uploads are listed under /repository/documents).
    Admins can narrow the list to one person's uploads with `uploaded_by`."""
    documents = session.scalars(
        select(Document)
        .where(
            visible_documents(user),
            Document.purpose == DocumentPurpose.CHECK,
            Document.uploaded_by == uploaded_by if uploaded_by else true(),
        )
        .order_by(Document.created_at.desc(), Document.id)
        .offset(offset)
        .limit(limit)
    )
    return [DocumentRead.model_validate(d) for d in documents]


@router.get("/{document_id}")
def get_document(document: VisibleDocument) -> DocumentRead:
    return DocumentRead.model_validate(document)


@router.get("/{document_id}/text")
def get_document_text(session: SessionDep, document: VisibleDocument) -> DocumentText:
    require_extracted(document)
    text = session.scalar(select(Document.extracted_text).where(Document.id == document.id))
    return DocumentText(document_id=document.id, text=text or "")


@router.get("/{document_id}/sections")
def list_sections(session: SessionDep, document: VisibleDocument) -> list[SectionRead]:
    require_extracted(document)
    sections = session.scalars(
        select(Section).where(Section.document_id == document.id).order_by(Section.start_char)
    )
    return [SectionRead.model_validate(s) for s in sections]


@router.get("/{document_id}/chunks")
def list_chunks(
    session: SessionDep,
    document: VisibleDocument,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> ChunkPage:
    require_extracted(document)
    where = Chunk.document_id == document.id
    total = session.scalar(select(func.count()).select_from(Chunk).where(where)) or 0
    chunks = session.scalars(
        select(Chunk).where(where).order_by(Chunk.index).offset(offset).limit(limit)
    )
    return ChunkPage(
        total=total,
        offset=offset,
        limit=limit,
        items=[ChunkRead.model_validate(c) for c in chunks],
    )
