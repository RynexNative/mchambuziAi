"""Comparison repository: past theses that new submissions are compared with. Admins only.

A document enters the repository only through these endpoints (CLAUDE.md principle 3).
Removing it from the repository keeps the document itself; it just stops being compared.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.activity.record import record_activity
from app.api.deps import AdminUser, SessionDep, SettingsDep
from app.api.documents import (
    MAX_TITLE_LENGTH,
    Enqueue,
    EnqueueDep,
    StorageDep,
    get_visible_document,
    store_upload,
    visible_documents,
)
from app.domain.enums import ActivityAction, DocumentStatus
from app.models.document import Document
from app.schemas.document import DocumentRead
from app.workers.embeddings import queue_embedding, remove_embeddings
from app.workers.fingerprints import fingerprint_config, index_document, remove_document

router = APIRouter(prefix="/repository/documents", tags=["repository"])


@router.post("", status_code=status.HTTP_201_CREATED)
def upload_to_repository(
    session: SessionDep,
    settings: SettingsDep,
    admin: AdminUser,
    storage: StorageDep,
    enqueue: EnqueueDep,
    file: Annotated[UploadFile, File(description="PDF or DOCX of a past thesis")],
    title: Annotated[str | None, Form(max_length=MAX_TITLE_LENGTH)] = None,
) -> DocumentRead:
    """Upload a document straight into the repository. It is indexed after ingestion."""
    document = store_upload(
        session, settings, admin, storage, enqueue, file, title, in_repository=True
    )
    return DocumentRead.model_validate(document)


def get_embedding_enqueuer(settings: SettingsDep) -> Enqueue:
    """Queue the sentence-embedding job. Tests replace this dependency."""
    return queue_embedding(settings)


EmbeddingEnqueueDep = Annotated[Enqueue, Depends(get_embedding_enqueuer)]


@router.post("/{document_id}")
def add_to_repository(
    session: SessionDep,
    settings: SettingsDep,
    admin: AdminUser,
    enqueue_embedding: EmbeddingEnqueueDep,
    document_id: uuid.UUID,
) -> DocumentRead:
    """Add a document that was already uploaded, for example a thesis that has been approved."""
    document = _locked(session, get_visible_document(session, admin, document_id))
    if document.status is DocumentStatus.FAILED:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Text extraction failed for this document; upload it again."
        )
    if not document.in_repository:
        record_activity(
            session,
            admin,
            ActivityAction.REPOSITORY_ADDED,
            target_type="document",
            target_id=document.id,
            details={"title": document.title},
        )
    document.in_repository = True
    extracted = document.status is DocumentStatus.EXTRACTED
    if extracted:
        index_document(session, document.id, fingerprint_config(settings))
    # Still uploaded: the ingestion job sees the flag and indexes the chunks when they exist.
    session.commit()
    if extracted:
        enqueue_embedding(document.id)  # searchable by meaning once the job has run
    return DocumentRead.model_validate(document)


@router.get("")
def list_repository(
    session: SessionDep,
    admin: AdminUser,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[DocumentRead]:
    documents = session.scalars(
        select(Document)
        .where(Document.in_repository, visible_documents(admin))
        .order_by(Document.created_at.desc(), Document.id)
        .offset(offset)
        .limit(limit)
    )
    return [DocumentRead.model_validate(d) for d in documents]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_repository(
    session: SessionDep, admin: AdminUser, document_id: uuid.UUID
) -> Response:
    document = _locked(session, get_visible_document(session, admin, document_id))
    if not document.in_repository:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document is not in the repository")
    document.in_repository = False
    record_activity(
        session,
        admin,
        ActivityAction.REPOSITORY_REMOVED,
        target_type="document",
        target_id=document.id,
        details={"title": document.title},
    )
    remove_document(session, document.id)
    remove_embeddings(session, document.id)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _locked(session: Session, document: Document) -> Document:
    """Reload the row with a lock. Ingestion updates the same row before it reads
    `in_repository`, so the two always run one after the other and the index stays complete."""
    session.refresh(document, with_for_update=True)
    return document
