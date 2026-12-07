"""Ingestion job: stored file -> extracted text, sections and chunks in the database."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from functools import lru_cache

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import get_session_factory
from app.detection.fingerprint import FingerprintConfig
from app.domain.enums import DocumentStatus
from app.ingestion.chunking import ChunkingConfig
from app.ingestion.extract import ExtractionError, ExtractionLimits, OcrFunc
from app.ingestion.ocr import tesseract_ocr
from app.ingestion.pipeline import IngestionResult, ingest
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.section import Section
from app.storage import get_storage
from app.workers.embeddings import queue_embedding
from app.workers.fingerprints import fingerprint_config, index_document

logger = logging.getLogger(__name__)
GENERIC_ERROR = "Text extraction failed. Try another copy of the file, or contact an admin."
MAX_ERROR_LENGTH = 500


def extraction_limits(settings: Settings) -> ExtractionLimits:
    return ExtractionLimits(
        max_pages=settings.max_pages,
        ocr_min_chars=settings.ocr_min_chars_per_page,
        ocr_dpi=settings.ocr_dpi,
        max_docx_uncompressed_bytes=settings.max_docx_uncompressed_mb * 1024 * 1024,
    )


def chunking_config(settings: Settings) -> ChunkingConfig:
    return ChunkingConfig(
        window_sentences=settings.chunk_window_sentences,
        stride_sentences=settings.chunk_stride_sentences,
        max_words=settings.chunk_max_words,
    )


@lru_cache
def _ocr(languages: str, timeout_seconds: int) -> OcrFunc:
    """Built on first use, so a worker without Tesseract still handles text PDFs and DOCX."""
    return tesseract_ocr(languages, timeout_seconds)


def lazy_ocr(settings: Settings) -> OcrFunc:
    def run(image: bytes) -> str:
        return _ocr(settings.ocr_languages, settings.ocr_timeout_seconds)(image)

    return run


def ingest_document(document_id: str) -> None:
    """RQ job entry point."""
    settings = get_settings()
    with get_session_factory()() as session:
        run_ingestion(
            session,
            uuid.UUID(document_id),
            settings,
            lazy_ocr(settings),
            queue_embedding(settings),
        )


def run_ingestion(
    session: Session,
    document_id: uuid.UUID,
    settings: Settings,
    ocr: OcrFunc | None,
    enqueue_embedding: Callable[[uuid.UUID], None] | None = None,
) -> None:
    """Extract, chunk and save. A repository document also gets its fingerprints now, and its
    sentence embeddings from a separate job (slow on CPU), queued with `enqueue_embedding`."""
    document = session.get(Document, document_id)
    if document is None:
        logger.warning("ingestion skipped: document %s no longer exists", document_id)
        return
    try:
        data = get_storage(settings).load(document.storage_key)
        result = ingest(
            data, document.mime_type, extraction_limits(settings), chunking_config(settings), ocr
        )
    except ExtractionError as exc:
        _fail(session, document, str(exc))
        return
    except Exception:
        logger.exception("ingestion failed for document %s", document_id)
        session.rollback()
        _fail(session, document, GENERIC_ERROR)
        return
    in_repository = save_result(session, document, result, fingerprint_config(settings))
    if in_repository and enqueue_embedding is not None:
        enqueue_embedding(document.id)
    logger.info(
        "ingested document %s: %d chunks, %d OCR pages",
        document_id,
        len(result.chunks),
        len(result.extracted.ocr_pages),
    )


def save_result(
    session: Session, document: Document, result: IngestionResult, fingerprint: FingerprintConfig
) -> bool:
    """Replace any earlier sections and chunks, so re-running the job is safe.

    Deleting the old chunks also drops their fingerprints (cascade). A repository document is
    indexed again in the same transaction, so the index never points at missing chunks.
    """
    session.execute(delete(Chunk).where(Chunk.document_id == document.id))
    session.execute(delete(Section).where(Section.document_id == document.id))
    session.add_all(
        Section(
            document_id=document.id,
            kind=section.kind,
            start_char=section.span.start,
            end_char=section.span.end,
            excluded=section.excluded,
        )
        for section in result.sections
    )
    session.add_all(
        Chunk(
            document_id=document.id,
            index=chunk.index,
            text=chunk.text,
            start_char=chunk.span.start,
            end_char=chunk.span.end,
            language=chunk.language,
            excluded=chunk.excluded,
            exclusion_reason=chunk.exclusion_reason,
        )
        for chunk in result.chunks
    )
    document.extracted_text = result.extracted.text
    document.language = result.language
    document.page_count = result.extracted.page_count
    document.ocr_page_count = len(result.extracted.ocr_pages)
    document.status = DocumentStatus.EXTRACTED
    document.error = None
    session.flush()
    # Read the flag from the database: an admin may have added the document during the job.
    in_repository = bool(
        session.scalar(select(Document.in_repository).where(Document.id == document.id))
    )
    if in_repository:
        index_document(session, document.id, fingerprint)
    session.commit()
    return in_repository


def _fail(session: Session, document: Document, message: str) -> None:
    document.status = DocumentStatus.FAILED
    document.error = message[:MAX_ERROR_LENGTH]
    session.commit()
