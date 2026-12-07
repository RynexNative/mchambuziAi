"""Chunk fingerprints: the exact-match index over repository documents (ADR 0004).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-07 06:01:27.085368
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0003'
down_revision: str | None = '0002'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('chunk_fingerprints',
    sa.Column('chunk_id', sa.Uuid(), nullable=False),
    sa.Column('fingerprint', sa.BigInteger(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('scheme', sa.String(length=32), nullable=False),
    sa.ForeignKeyConstraint(['chunk_id'], ['chunks.id'], name=op.f('fk_chunk_fingerprints_chunk_id_chunks'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_chunk_fingerprints_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('chunk_id', 'fingerprint', name=op.f('pk_chunk_fingerprints'))
    )
    op.create_index(op.f('ix_chunk_fingerprints_document_id'), 'chunk_fingerprints', ['document_id'], unique=False)
    op.create_index(op.f('ix_chunk_fingerprints_fingerprint'), 'chunk_fingerprints', ['fingerprint'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_chunk_fingerprints_fingerprint'), table_name='chunk_fingerprints')
    op.drop_index(op.f('ix_chunk_fingerprints_document_id'), table_name='chunk_fingerprints')
    op.drop_table('chunk_fingerprints')
