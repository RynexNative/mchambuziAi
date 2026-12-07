"""Initial schema: data contracts from CLAUDE.md section 9, plus users and institutions.

Also enables the pgvector extension; vector columns arrive in Phase 3 once the
embedding benchmark has fixed the model (and therefore the dimension).

Revision ID: 0001
Revises:
Create Date: 2026-12-05 04:00:35.199969
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('institutions',
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_institutions')),
    sa.UniqueConstraint('name', name=op.f('uq_institutions_name'))
    )
    op.create_table('users',
    sa.Column('email', sa.String(length=320), nullable=False),
    sa.Column('password_hash', sa.String(length=255), nullable=False),
    sa.Column('role', sa.Enum('lecturer', 'admin', name='userrole', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('institution_id', sa.Uuid(), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], name=op.f('fk_users_institution_id_institutions'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_index(op.f('ix_users_institution_id'), 'users', ['institution_id'], unique=False)
    op.create_table('documents',
    sa.Column('title', sa.String(length=500), nullable=False),
    sa.Column('filename', sa.String(length=255), nullable=False),
    sa.Column('mime_type', sa.Enum('application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', name='mimetype', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('uploaded_by', sa.Uuid(), nullable=False),
    sa.Column('institution_id', sa.Uuid(), nullable=True),
    sa.Column('language', sa.Enum('en', 'sw', 'mixed', name='language', native_enum=False, create_constraint=True), nullable=True),
    sa.Column('in_repository', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('status', sa.Enum('uploaded', 'extracted', 'failed', name='documentstatus', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['institution_id'], ['institutions.id'], name=op.f('fk_documents_institution_id_institutions'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], name=op.f('fk_documents_uploaded_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_documents'))
    )
    op.create_index(op.f('ix_documents_institution_id'), 'documents', ['institution_id'], unique=False)
    op.create_index(op.f('ix_documents_uploaded_by'), 'documents', ['uploaded_by'], unique=False)
    op.create_table('analyses',
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('status', sa.Enum('queued', 'running', 'completed', 'failed', name='analysisstatus', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('progress', sa.Integer(), nullable=False),
    sa.Column('stage', sa.String(length=50), nullable=True),
    sa.Column('config_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('error', sa.Text(), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('progress BETWEEN 0 AND 100', name=op.f('ck_analyses_progress_range')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_analyses_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_analyses'))
    )
    op.create_index(op.f('ix_analyses_document_id'), 'analyses', ['document_id'], unique=False)
    op.create_table('chunks',
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('index', sa.Integer(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('start_char', sa.Integer(), nullable=False),
    sa.Column('end_char', sa.Integer(), nullable=False),
    sa.Column('language', sa.Enum('en', 'sw', 'mixed', name='language', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('excluded', sa.Boolean(), nullable=False),
    sa.Column('exclusion_reason', sa.String(length=100), nullable=True),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.CheckConstraint('start_char >= 0 AND end_char >= start_char', name=op.f('ck_chunks_valid_span')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_chunks_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_chunks')),
    sa.UniqueConstraint('document_id', 'index', name='uq_chunks_document_id_index')
    )
    op.create_index(op.f('ix_chunks_document_id'), 'chunks', ['document_id'], unique=False)
    op.create_table('sections',
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('kind', sa.Enum('title_page', 'toc', 'abstract', 'body', 'references', 'appendix', 'other', name='sectionkind', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('start_char', sa.Integer(), nullable=False),
    sa.Column('end_char', sa.Integer(), nullable=False),
    sa.Column('excluded', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.CheckConstraint('start_char >= 0 AND end_char >= start_char', name=op.f('ck_sections_valid_span')),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_sections_document_id_documents'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sections'))
    )
    op.create_index(op.f('ix_sections_document_id'), 'sections', ['document_id'], unique=False)
    op.create_table('matches',
    sa.Column('analysis_id', sa.Uuid(), nullable=False),
    sa.Column('chunk_id', sa.Uuid(), nullable=False),
    sa.Column('source_type', sa.Enum('repository', 'openalex', 'crossref', 'core', 'semantic_scholar', 'web', name='sourcetype', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('source_ref', sa.String(length=2048), nullable=False),
    sa.Column('source_title', sa.String(length=1000), nullable=True),
    sa.Column('source_text', sa.Text(), nullable=False),
    sa.Column('match_type', sa.Enum('exact', 'paraphrase', 'translation', name='matchtype', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('similarity', sa.Double(), nullable=False),
    sa.Column('verdict', sa.Enum('plagiarism', 'common_academic_phrase', 'properly_cited', 'false_match', 'unverified', name='verdict', native_enum=False, create_constraint=True), nullable=False),
    sa.Column('confidence', sa.Double(), nullable=True),
    sa.Column('explanation', sa.Text(), nullable=True),
    sa.Column('excluded_by_user', sa.Boolean(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.CheckConstraint('confidence IS NULL OR confidence BETWEEN 0 AND 1', name=op.f('ck_matches_confidence_range')),
    sa.CheckConstraint('similarity BETWEEN 0 AND 1', name=op.f('ck_matches_similarity_range')),
    sa.ForeignKeyConstraint(['analysis_id'], ['analyses.id'], name=op.f('fk_matches_analysis_id_analyses'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['chunk_id'], ['chunks.id'], name=op.f('fk_matches_chunk_id_chunks'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_matches'))
    )
    op.create_index(op.f('ix_matches_analysis_id'), 'matches', ['analysis_id'], unique=False)
    op.create_index(op.f('ix_matches_chunk_id'), 'matches', ['chunk_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_matches_chunk_id'), table_name='matches')
    op.drop_index(op.f('ix_matches_analysis_id'), table_name='matches')
    op.drop_table('matches')
    op.drop_index(op.f('ix_sections_document_id'), table_name='sections')
    op.drop_table('sections')
    op.drop_index(op.f('ix_chunks_document_id'), table_name='chunks')
    op.drop_table('chunks')
    op.drop_index(op.f('ix_analyses_document_id'), table_name='analyses')
    op.drop_table('analyses')
    op.drop_index(op.f('ix_documents_uploaded_by'), table_name='documents')
    op.drop_index(op.f('ix_documents_institution_id'), table_name='documents')
    op.drop_table('documents')
    op.drop_index(op.f('ix_users_institution_id'), table_name='users')
    op.drop_table('users')
    op.drop_table('institutions')
    op.execute("DROP EXTENSION IF EXISTS vector")
