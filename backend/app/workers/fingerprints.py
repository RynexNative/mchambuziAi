"""Keep the exact-match index in step with the comparison repository.

Callers commit. Fingerprinting is fast (hashing only), so the API indexes an already-extracted
document inside the request, and ingestion indexes a repository upload as soon as it is chunked.
"""

from __future__ import annotations

import uuid

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.detection.fingerprint import FingerprintConfig, fingerprints
from app.models.chunk import Chunk
from app.models.fingerprint import ChunkFingerprint

INSERT_BATCH = 5000


def fingerprint_config(settings: Settings) -> FingerprintConfig:
    return FingerprintConfig(
        shingle_size=settings.shingle_size, min_match_words=settings.min_match_words
    )


def index_document(session: Session, document_id: uuid.UUID, config: FingerprintConfig) -> int:
    """Replace the document's fingerprints. Excluded chunks are never indexed. Returns rows."""
    remove_document(session, document_id)
    chunks = session.execute(
        select(Chunk.id, Chunk.text).where(Chunk.document_id == document_id, ~Chunk.excluded)
    )
    rows = [
        {
            "chunk_id": chunk_id,
            "fingerprint": value,
            "document_id": document_id,
            "scheme": config.scheme,
        }
        for chunk_id, text in chunks
        for value in fingerprints(text, config)
    ]
    for start in range(0, len(rows), INSERT_BATCH):
        session.execute(insert(ChunkFingerprint), rows[start : start + INSERT_BATCH])
    return len(rows)


def remove_document(session: Session, document_id: uuid.UUID) -> None:
    session.execute(delete(ChunkFingerprint).where(ChunkFingerprint.document_id == document_id))
