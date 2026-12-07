"""Winnowed shingle fingerprints of repository chunks: the exact-match index (ADR 0004).

Only chunks of documents in the comparison repository are indexed, and only chunks that count
(references, title pages and cited quotations are left out).
"""

import uuid

from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ChunkFingerprint(Base):
    __tablename__ = "chunk_fingerprints"

    chunk_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True
    )
    fingerprint: Mapped[int] = mapped_column(BigInteger, primary_key=True, index=True)
    # Denormalised so a document can be dropped from the index in one statement.
    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    # Shingle size, minimum match length and normalisation version; never compare across schemes.
    scheme: Mapped[str] = mapped_column(String(32))
