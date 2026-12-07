"""Document ingestion columns: storage key, extracted text, page counts, error.

`extracted_text` is the text that every section and chunk offset points into.
`storage_key` is NOT NULL without a default: no documents exist before Phase 1.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-06 19:26:40.119137
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("storage_key", sa.String(length=255), nullable=False))
    op.add_column("documents", sa.Column("extracted_text", sa.Text(), nullable=True))
    op.add_column("documents", sa.Column("page_count", sa.Integer(), nullable=True))
    op.add_column(
        "documents",
        sa.Column("ocr_page_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("documents", sa.Column("error", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("documents", "error")
    op.drop_column("documents", "ocr_page_count")
    op.drop_column("documents", "page_count")
    op.drop_column("documents", "extracted_text")
    op.drop_column("documents", "storage_key")
