"""documents.purpose: a check, or a thesis put straight into the thesis library

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-08 18:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PURPOSES = ("check", "library")


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column(
            "purpose",
            sa.Enum(*PURPOSES, name="documentpurpose", native_enum=False, create_constraint=True),
            server_default="check",
            nullable=False,
        ),
    )
    # Uploads straight into the library were logged as `repository_added` with no
    # `document_uploaded` event; documents older than the activity log (0006) have no events.
    # Only documents still in the library change: one that was removed from it earlier stays
    # visible under Documents, as before, rather than being hidden by a migration.
    op.execute(
        sa.text(
            """
            UPDATE documents d SET purpose = 'library'
            WHERE d.in_repository
            AND NOT EXISTS (
                SELECT 1 FROM activity_events e
                WHERE e.target_id = d.id AND e.action = 'document_uploaded'
            )
            """
        )
    )


def downgrade() -> None:
    op.drop_column("documents", "purpose")
