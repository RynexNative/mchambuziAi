"""Sentence embeddings of repository documents: the semantic index (ADR 0005).

Only documents in the comparison repository are indexed, and only sentences of counted chunks.
Vectors are stored as half precision (`halfvec`), which halves storage; cosine scores change by
about 0.001, far below any threshold step we use.
"""

import uuid

from pgvector.sqlalchemy import HALFVEC
from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import Language
from app.models.base import Base, UUIDPrimaryKeyMixin, enum_column_type

# LaBSE (ADR 0002). Another model with another size needs a migration; the worker checks.
EMBEDDING_DIMENSION = 768


class SentenceEmbedding(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "sentence_embeddings"
    __table_args__ = (
        CheckConstraint("start_char >= 0 AND end_char > start_char", name="valid_span"),
        Index(
            "ix_sentence_embeddings_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "halfvec_cosine_ops"},
        ),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chunks.id", ondelete="CASCADE"))
    start_char: Mapped[int]  # offsets in the document's extracted text
    end_char: Mapped[int]
    language: Mapped[Language] = mapped_column(enum_column_type(Language))
    # Never compare vectors made by different models (CLAUDE.md section 6).
    embedding_model: Mapped[str] = mapped_column(String(255))
    embedding: Mapped[list[float]] = mapped_column(HALFVEC(EMBEDDING_DIMENSION))
