"""Comparison repository ("thesis library" in the UI): past theses that new submissions are
compared with, grouped into categories. Admins only.

A document enters the repository only through these endpoints (CLAUDE.md principle 3), and
always into a category of the admin's institution (ADR 0009): an institution creates at least
one category before its library takes documents. Removing a check from the repository keeps it
(it just stops being compared); removing a document that was uploaded straight into the library
deletes it, since it has no other use.
"""

from __future__ import annotations

import logging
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
from sqlalchemy import func, select, true
from sqlalchemy.orm import Session

from app.activity.record import record_activity
from app.api.deps import AdminUser, MemberUser, SessionDep, SettingsDep
from app.api.documents import (
    MAX_TITLE_LENGTH,
    Enqueue,
    EnqueueDep,
    StorageDep,
    get_visible_document,
    store_upload,
    visible_documents,
)
from app.domain.enums import ActivityAction, DocumentPurpose, DocumentStatus
from app.models.document import Document
from app.models.library_category import LibraryCategory
from app.models.user import User
from app.schemas.document import DocumentRead
from app.schemas.library import CategoryCreate, CategoryRead, CategoryUpdate, LibraryPlacement
from app.workers.embeddings import queue_embedding, remove_embeddings
from app.workers.fingerprints import fingerprint_config, index_document, remove_document

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/repository/documents", tags=["repository"])
categories_router = APIRouter(prefix="/repository/categories", tags=["repository"])

NO_CATEGORIES = "Create a library category first."


# --- Categories ------------------------------------------------------------------------------


def _category(session: Session, admin: User, category_id: uuid.UUID) -> LibraryCategory:
    """A category of the admin's institution; others are 404 so their ids do not leak."""
    category = session.get(LibraryCategory, category_id)
    if category is None or category.institution_id != admin.institution_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    return category


def _placement(session: Session, admin: User, category_id: uuid.UUID) -> LibraryCategory:
    """The category a document is being put into. Says so plainly when there are none yet."""
    has_any = session.scalar(
        select(func.count())
        .select_from(LibraryCategory)
        .where(LibraryCategory.institution_id == admin.institution_id)
    )
    if not has_any:
        raise HTTPException(status.HTTP_409_CONFLICT, NO_CATEGORIES)
    return _category(session, admin, category_id)


def _name_taken(
    session: Session, admin: User, name: str, except_id: uuid.UUID | None = None
) -> bool:
    """Names are unique per institution, ignoring case ("Elimu" and "elimu" are one)."""
    return bool(
        session.scalar(
            select(func.count())
            .select_from(LibraryCategory)
            .where(
                LibraryCategory.institution_id == admin.institution_id,
                func.lower(LibraryCategory.name) == name.lower(),
                LibraryCategory.id != except_id if except_id else true(),
            )
        )
    )


def _document_counts(session: Session, user: User) -> dict[uuid.UUID, int]:
    rows = session.execute(
        select(Document.category_id, func.count())
        .where(Document.in_repository, Document.institution_id == user.institution_id)
        .group_by(Document.category_id)
    )
    return {category_id: count for category_id, count in rows if category_id is not None}


def _read(category: LibraryCategory, count: int) -> CategoryRead:
    return CategoryRead(
        id=category.id,
        name=category.name,
        description=category.description,
        created_at=category.created_at,
        document_count=count,
    )


@categories_router.get("")
def list_categories(session: SessionDep, user: MemberUser) -> list[CategoryRead]:
    """The institution's categories by name, each with its number of library documents.

    Lecturers may read them too: they choose categories when they narrow an analysis.
    """
    counts = _document_counts(session, user)
    categories = session.scalars(
        select(LibraryCategory)
        .where(LibraryCategory.institution_id == user.institution_id)
        .order_by(func.lower(LibraryCategory.name), LibraryCategory.id)
    )
    return [_read(c, counts.get(c.id, 0)) for c in categories]


@categories_router.post("", status_code=status.HTTP_201_CREATED)
def create_category(session: SessionDep, admin: AdminUser, body: CategoryCreate) -> CategoryRead:
    assert admin.institution_id is not None  # institution admins always have one
    if _name_taken(session, admin, body.name):
        raise HTTPException(status.HTTP_409_CONFLICT, "A category with this name already exists.")
    category = LibraryCategory(
        institution_id=admin.institution_id, name=body.name, description=body.description
    )
    session.add(category)
    session.flush()
    record_activity(
        session,
        admin,
        ActivityAction.CATEGORY_CREATED,
        target_type="category",
        target_id=category.id,
        details={"name": category.name},
    )
    session.commit()
    return _read(category, 0)


@categories_router.patch("/{category_id}")
def update_category(
    session: SessionDep, admin: AdminUser, category_id: uuid.UUID, body: CategoryUpdate
) -> CategoryRead:
    category = _category(session, admin, category_id)
    changes: dict[str, str | None] = {}
    if body.name is not None and body.name != category.name:
        if _name_taken(session, admin, body.name, except_id=category.id):
            raise HTTPException(
                status.HTTP_409_CONFLICT, "A category with this name already exists."
            )
        changes["old_name"] = category.name
        category.name = body.name
    if "description" in body.model_fields_set and body.description != category.description:
        category.description = body.description
        changes["description"] = "changed"
    if changes:
        record_activity(
            session,
            admin,
            ActivityAction.CATEGORY_UPDATED,
            target_type="category",
            target_id=category.id,
            details={"name": category.name, **changes},
        )
    session.commit()
    return _read(category, _document_counts(session, admin).get(category.id, 0))


@categories_router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(session: SessionDep, admin: AdminUser, category_id: uuid.UUID) -> Response:
    """Only an empty category can be deleted: move or remove its documents first."""
    category = _category(session, admin, category_id)
    in_use = session.scalar(
        select(func.count()).select_from(Document).where(Document.category_id == category.id)
    )
    if in_use:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This category still has documents. Move them to another category first.",
        )
    record_activity(
        session,
        admin,
        ActivityAction.CATEGORY_DELETED,
        target_type="category",
        target_id=category.id,
        details={"name": category.name},
    )
    session.delete(category)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Documents -------------------------------------------------------------------------------


@router.post("", status_code=status.HTTP_201_CREATED)
def upload_to_repository(
    session: SessionDep,
    settings: SettingsDep,
    admin: AdminUser,
    storage: StorageDep,
    enqueue: EnqueueDep,
    file: Annotated[UploadFile, File(description="PDF or DOCX of a past thesis")],
    category_id: Annotated[uuid.UUID, Form(description="Its category in the library")],
    title: Annotated[str | None, Form(max_length=MAX_TITLE_LENGTH)] = None,
) -> DocumentRead:
    """Upload a document straight into a library category. It is indexed after ingestion."""
    category = _placement(session, admin, category_id)
    document = store_upload(
        session,
        settings,
        admin,
        storage,
        enqueue,
        file,
        title,
        in_repository=True,
        category_id=category.id,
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
    body: LibraryPlacement,
) -> DocumentRead:
    """Add a document that was already uploaded (for example an approved thesis) to a category.
    Adding one that is already in the library only moves it to the given category."""
    category = _placement(session, admin, body.category_id)
    document = _locked(session, get_visible_document(session, admin, document_id))
    if document.in_repository:
        _move(session, admin, document, category)
        session.commit()
        return DocumentRead.model_validate(document)
    if document.status is DocumentStatus.FAILED:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Text extraction failed for this document; upload it again."
        )
    record_activity(
        session,
        admin,
        ActivityAction.REPOSITORY_ADDED,
        target_type="document",
        target_id=document.id,
        details={"title": document.title, "category": category.name},
    )
    document.in_repository = True
    document.category_id = category.id
    extracted = document.status is DocumentStatus.EXTRACTED
    if extracted:
        index_document(session, document.id, fingerprint_config(settings))
    # Still uploaded: the ingestion job sees the flag and indexes the chunks when they exist.
    session.commit()
    if extracted:
        enqueue_embedding(document.id)  # searchable by meaning once the job has run
    return DocumentRead.model_validate(document)


def _move(session: Session, admin: User, document: Document, category: LibraryCategory) -> None:
    if document.category_id == category.id:
        return
    record_activity(
        session,
        admin,
        ActivityAction.REPOSITORY_MOVED,
        target_type="document",
        target_id=document.id,
        details={"title": document.title, "category": category.name},
    )
    document.category_id = category.id


@router.patch("/{document_id}")
def move_in_repository(
    session: SessionDep, admin: AdminUser, document_id: uuid.UUID, body: LibraryPlacement
) -> DocumentRead:
    """Move a library document to another category."""
    document = _locked(session, get_visible_document(session, admin, document_id))
    if not document.in_repository:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document is not in the repository")
    _move(session, admin, document, _category(session, admin, body.category_id))
    session.commit()
    return DocumentRead.model_validate(document)


@router.get("")
def list_repository(
    session: SessionDep,
    admin: AdminUser,
    category_id: uuid.UUID | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[DocumentRead]:
    """Library documents, newest first; `category_id` narrows the list to one category."""
    documents = session.scalars(
        select(Document)
        .where(
            Document.in_repository,
            visible_documents(admin),
            Document.category_id == category_id if category_id else true(),
        )
        .order_by(Document.created_at.desc(), Document.id)
        .offset(offset)
        .limit(limit)
    )
    return [DocumentRead.model_validate(d) for d in documents]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_repository(
    session: SessionDep, admin: AdminUser, storage: StorageDep, document_id: uuid.UUID
) -> Response:
    """Stop comparing with a document. A library upload is deleted with its file; a check
    stays under Documents with its analyses."""
    document = _locked(session, get_visible_document(session, admin, document_id))
    if not document.in_repository:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document is not in the repository")
    delete = document.purpose is DocumentPurpose.LIBRARY
    record_activity(
        session,
        admin,
        ActivityAction.REPOSITORY_REMOVED,
        target_type="document",
        target_id=document.id,
        details={"title": document.title, "deleted": delete},
    )
    remove_document(session, document.id)
    remove_embeddings(session, document.id)
    storage_key = document.storage_key
    if delete:
        session.delete(document)  # sections, chunks and analyses go with it (ON DELETE CASCADE)
    else:
        document.in_repository = False
        document.category_id = None
    session.commit()
    if delete:
        try:
            storage.delete(storage_key)
        except Exception:  # the row is gone; a leftover file is harmless and only logged
            logger.exception("could not delete the file of document %s", document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _locked(session: Session, document: Document) -> Document:
    """Reload the row with a lock. Ingestion updates the same row before it reads
    `in_repository`, so the two always run one after the other and the index stays complete."""
    session.refresh(document, with_for_update=True)
    return document
