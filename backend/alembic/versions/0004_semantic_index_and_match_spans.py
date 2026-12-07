"""Semantic index (sentence embeddings, HNSW cosine on halfvec) and match spans (ADR 0005).

Existing matches get the span of their chunk.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-07 09:01:16.662348
"""

from collections.abc import Sequence

import pgvector.sqlalchemy.halfvec
import sqlalchemy as sa
from alembic import op

revision: str = '0004'
down_revision: str | None = '0003'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('sentence_embeddings',
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('chunk_id', sa.Uuid(), nullable=False),
    sa.Column('start_char', sa.Integer(), nullable=False),
    sa.Column('end_char', sa.Integer(), nullable=False),
    sa.Column('language', sa.Enum('en', 'sw', 'mixed', name='language', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('embedding_model', sa.String(length=255), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.halfvec.HALFVEC(dim=768), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.CheckConstraint('start_char >= 0 AND end_char > start_char', name=op.f('ck_sentence_embeddings_valid_span')),
    sa.ForeignKeyConstraint(['chunk_id'], ['chunks.id'], name=op.f('fk_sentence_embeddings_chunk_id_chunks'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_sentence_embeddings_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sentence_embeddings'))
    )
    op.create_index(op.f('ix_sentence_embeddings_document_id'), 'sentence_embeddings', ['document_id'], unique=False)
    op.create_index('ix_sentence_embeddings_embedding_hnsw', 'sentence_embeddings', ['embedding'], unique=False, postgresql_using='hnsw', postgresql_ops={'embedding': 'halfvec_cosine_ops'})
    op.add_column('matches', sa.Column('start_char', sa.Integer(), nullable=True))
    op.add_column('matches', sa.Column('end_char', sa.Integer(), nullable=True))
    op.execute(
        "UPDATE matches SET start_char = chunks.start_char, end_char = chunks.end_char "
        "FROM chunks WHERE chunks.id = matches.chunk_id"
    )
    op.alter_column('matches', 'start_char', nullable=False)
    op.alter_column('matches', 'end_char', nullable=False)
    op.create_check_constraint(
        op.f('ck_matches_valid_span'), 'matches', 'start_char >= 0 AND end_char >= start_char'
    )


def downgrade() -> None:
    op.drop_constraint(op.f('ck_matches_valid_span'), 'matches', type_='check')
    op.drop_column('matches', 'end_char')
    op.drop_column('matches', 'start_char')
    op.drop_index('ix_sentence_embeddings_embedding_hnsw', table_name='sentence_embeddings', postgresql_using='hnsw', postgresql_ops={'embedding': 'halfvec_cosine_ops'})
    op.drop_index(op.f('ix_sentence_embeddings_document_id'), table_name='sentence_embeddings')
    op.drop_table('sentence_embeddings')
