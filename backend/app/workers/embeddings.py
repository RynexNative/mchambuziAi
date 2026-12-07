"""The semantic index: sentence embeddings of repository documents, and nearest-neighbour search.

Embedding takes seconds to minutes on CPU, so it runs as its own job on the ingestion queue,
never inside a request. A document is searchable once its job has finished.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Sequence

from sqlalchemy import ColumnElement, delete, insert, select, text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_session_factory
from app.detection.semantic import Neighbour, SemanticUnit, semantic_units
from app.domain.enums import DocumentStatus, Language
from app.embeddings import Embedder, get_embedder
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.embedding import EMBEDDING_DIMENSION, SentenceEmbedding

logger = logging.getLogger(__name__)
INSERT_BATCH = 500
EMBEDDING_JOB = "app.workers.embeddings.embed_repository_document"

Enqueue = Callable[[uuid.UUID], None]


def queue_embedding(settings: Settings) -> Enqueue:
    """Enqueue the embedding job (the API and the ingestion job use this; tests replace it)."""
    from app.workers.queue import INGESTION_QUEUE, get_queue

    def enqueue(document_id: uuid.UUID) -> None:
        get_queue(INGESTION_QUEUE).enqueue(
            EMBEDDING_JOB, str(document_id), job_timeout=settings.ingestion_timeout_seconds
        )

    return enqueue


def check_dimension(embedder: Embedder) -> None:
    if embedder.dimension != EMBEDDING_DIMENSION:
        raise RuntimeError(
            f"{embedder.model_name} makes {embedder.dimension}-dimension vectors but the index "
            f"stores {EMBEDDING_DIMENSION}; a migration is needed to change the model"
        )


def document_units(
    session: Session, document: Document, *, max_words: int, min_words: int
) -> list[SemanticUnit]:
    """Sentences of the document's counted chunks."""
    text_value = session.scalar(select(Document.extracted_text).where(Document.id == document.id))
    chunks = session.execute(
        select(Chunk.id, Chunk.start_char, Chunk.end_char).where(
            Chunk.document_id == document.id, ~Chunk.excluded
        )
    ).all()
    return semantic_units(
        text_value or "",
        [(chunk_id, start, end) for chunk_id, start, end in chunks],
        max_words=max_words,
        min_words=min_words,
        default_language=document.language or Language.MIXED,
    )


def embed_repository_document(document_id: str) -> None:
    """RQ job entry point."""
    settings = get_settings()
    with get_session_factory()() as session:
        index_embeddings(session, uuid.UUID(document_id), get_embedder(settings), settings)


def index_embeddings(
    session: Session, document_id: uuid.UUID, embedder: Embedder, settings: Settings
) -> int:
    """Replace the document's sentence embeddings, if it is (still) an extracted repository
    document. Returns the number of sentences indexed."""
    document = session.get(Document, document_id)
    if document is None or not document.in_repository:
        return 0
    if document.status is not DocumentStatus.EXTRACTED:
        return 0  # the ingestion job queues this job again once chunks exist
    check_dimension(embedder)
    units = document_units(
        session,
        document,
        max_words=settings.chunk_max_words,
        min_words=settings.semantic_min_words,
    )
    vectors = embedder.embed([u.text for u in units])
    # Lock and re-check: an admin may have removed the document while we were embedding.
    session.refresh(document, with_for_update=True)
    remove_embeddings(session, document_id)
    if not document.in_repository:
        session.commit()
        return 0
    rows = [
        {
            "id": uuid.uuid4(),
            "document_id": document_id,
            "chunk_id": unit.chunk_id,
            "start_char": unit.start,
            "end_char": unit.end,
            "language": unit.language,
            "embedding_model": embedder.model_name,
            "embedding": vector,
        }
        for unit, vector in zip(units, vectors, strict=True)
    ]
    for start in range(0, len(rows), INSERT_BATCH):
        session.execute(insert(SentenceEmbedding), rows[start : start + INSERT_BATCH])
    session.commit()
    logger.info("embedded %d sentences of document %s", len(rows), document_id)
    return len(rows)


def remove_embeddings(session: Session, document_id: uuid.UUID) -> None:
    session.execute(delete(SentenceEmbedding).where(SentenceEmbedding.document_id == document_id))


def nearest(
    session: Session,
    vectors: Sequence[Sequence[float]],
    model: str,
    in_scope: ColumnElement[bool],
    top_k: int,
) -> list[list[Neighbour]]:
    """The `top_k` closest repository sentences for each vector, made by the same model."""
    if session.get_bind().dialect.name != "postgresql":
        return _nearest_in_python(session, vectors, model, in_scope, top_k)
    # Keep scanning the HNSW graph until enough rows pass the scope filter (pgvector >= 0.8).
    session.execute(text("SET LOCAL hnsw.iterative_scan = relaxed_order"))
    results = []
    for vector in vectors:
        distance = SentenceEmbedding.embedding.cosine_distance(vector)
        rows = session.execute(
            select(
                SentenceEmbedding.document_id,
                SentenceEmbedding.start_char,
                SentenceEmbedding.end_char,
                SentenceEmbedding.language,
                distance,
            )
            .join(Document, Document.id == SentenceEmbedding.document_id)
            .where(SentenceEmbedding.embedding_model == model, in_scope)
            .order_by(distance)
            .limit(top_k)
        ).all()
        results.append(
            [Neighbour(d, s, e, lang, 1.0 - float(dist)) for d, s, e, lang, dist in rows]
        )
    return results


def _nearest_in_python(
    session: Session,
    vectors: Sequence[Sequence[float]],
    model: str,
    in_scope: ColumnElement[bool],
    top_k: int,
) -> list[list[Neighbour]]:
    """Exact search for databases without pgvector (unit tests on SQLite)."""
    rows = session.execute(
        select(
            SentenceEmbedding.document_id,
            SentenceEmbedding.start_char,
            SentenceEmbedding.end_char,
            SentenceEmbedding.language,
            SentenceEmbedding.embedding,
        )
        .join(Document, Document.id == SentenceEmbedding.document_id)
        .where(SentenceEmbedding.embedding_model == model, in_scope)
    ).all()
    results = []
    for vector in vectors:
        scored = [
            Neighbour(d, s, e, lang, sum(a * b for a, b in zip(vector, stored, strict=True)))
            for d, s, e, lang, stored in rows
        ]
        results.append(sorted(scored, key=lambda n: -n.similarity)[:top_k])
    return results
