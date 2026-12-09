"""thesis library categories: every library document belongs to one

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-08 20:00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_CATEGORY = "General"  # existing library documents go here; admins can rename it
ACTIONS_BEFORE = (
    "login",
    "login_failed",
    "password_changed",
    "user_created",
    "user_updated",
    "user_password_reset",
    "institution_created",
    "institution_updated",
    "document_uploaded",
    "analysis_started",
    "match_excluded",
    "match_included",
    "source_excluded",
    "source_included",
    "report_exported",
    "repository_added",
    "repository_removed",
)
ACTIONS_AFTER = (
    *ACTIONS_BEFORE,
    "repository_moved",
    "category_created",
    "category_updated",
    "category_deleted",
)
LIBRARY_CHECK = (
    "(in_repository AND category_id IS NOT NULL) OR (NOT in_repository AND category_id IS NULL)"
)


def _action_check(actions: Sequence[str]) -> str:
    return "action IN (" + ", ".join(f"'{a}'" for a in actions) + ")"


def upgrade() -> None:
    op.create_table(
        "library_categories",
        sa.Column("institution_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=300), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["institution_id"],
            ["institutions.id"],
            name=op.f("fk_library_categories_institution_id_institutions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_library_categories")),
        sa.UniqueConstraint(
            "institution_id", "name", name=op.f("uq_library_categories_institution_id")
        ),
    )
    op.create_index(
        op.f("ix_library_categories_institution_id"),
        "library_categories",
        ["institution_id"],
        unique=False,
    )
    op.add_column("documents", sa.Column("category_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_documents_category_id_library_categories"),
        "documents",
        "library_categories",
        ["category_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(op.f("ix_documents_category_id"), "documents", ["category_id"], unique=False)
    _put_library_documents_in_a_category()
    op.create_check_constraint("library_category", "documents", LIBRARY_CHECK)

    op.drop_constraint(op.f("ck_activity_events_activityaction"), "activity_events", type_="check")
    op.create_check_constraint("activityaction", "activity_events", _action_check(ACTIONS_AFTER))


def _put_library_documents_in_a_category() -> None:
    bind = op.get_bind()
    # A library document always belongs to an institution (its uploader's); older rows may lack it.
    bind.execute(
        sa.text(
            "UPDATE documents d SET institution_id = u.institution_id FROM users u "
            "WHERE d.uploaded_by = u.id AND d.in_repository AND d.institution_id IS NULL"
        )
    )
    # Without any institution it cannot be placed: it stops being a comparison source.
    bind.execute(
        sa.text("UPDATE documents SET in_repository = false "
                "WHERE in_repository AND institution_id IS NULL")
    )
    institutions = bind.execute(
        sa.text("SELECT DISTINCT institution_id FROM documents WHERE in_repository")
    ).scalars()
    for institution_id in list(institutions):
        category_id = uuid.uuid4()
        bind.execute(
            sa.text(
                "INSERT INTO library_categories (id, institution_id, name) "
                "VALUES (:id, :institution, :name)"
            ),
            {"id": category_id, "institution": institution_id, "name": DEFAULT_CATEGORY},
        )
        bind.execute(
            sa.text(
                "UPDATE documents SET category_id = :category "
                "WHERE in_repository AND institution_id = :institution"
            ),
            {"category": category_id, "institution": institution_id},
        )


def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM activity_events WHERE action IN "
            "('repository_moved', 'category_created', 'category_updated', 'category_deleted')"
        )
    )
    op.drop_constraint(op.f("ck_activity_events_activityaction"), "activity_events", type_="check")
    op.create_check_constraint("activityaction", "activity_events", _action_check(ACTIONS_BEFORE))
    op.drop_constraint(op.f("ck_documents_library_category"), "documents", type_="check")
    op.drop_index(op.f("ix_documents_category_id"), table_name="documents")
    op.drop_constraint(
        op.f("fk_documents_category_id_library_categories"), "documents", type_="foreignkey"
    )
    op.drop_column("documents", "category_id")
    op.drop_index(op.f("ix_library_categories_institution_id"), table_name="library_categories")
    op.drop_table("library_categories")
