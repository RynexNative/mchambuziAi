"""platform admins, account status and the activity log

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-07 18:40:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROLES_BEFORE = ("lecturer", "admin")
ROLES_AFTER = ("lecturer", "admin", "platform_admin")
ACTIONS = (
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
DEFAULT_INSTITUTION = "Default institution"


def _role_check(roles: Sequence[str]) -> str:
    return "role IN (" + ", ".join(f"'{r}'" for r in roles) + ")"


def upgrade() -> None:
    op.add_column("users", sa.Column("full_name", sa.String(length=200), nullable=True))
    op.add_column(
        "users", sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False)
    )
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "users", sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), server_default="0", nullable=False),
    )
    op.drop_constraint(op.f("ck_users_userrole"), "users", type_="check")
    op.alter_column(  # VARCHAR(8) fits "lecturer"; "platform_admin" needs 14
        "users", "role", type_=sa.String(length=14), existing_type=sa.String(length=8)
    )
    op.create_check_constraint("userrole", "users", _role_check(ROLES_AFTER))
    op.add_column(
        "institutions",
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    _give_admins_an_institution()

    op.create_table(
        "activity_events",
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("institution_id", sa.Uuid(), nullable=True),
        sa.Column(
            "action",
            sa.Enum(*ACTIONS, name="activityaction", native_enum=False, create_constraint=True),
            nullable=False,
        ),
        sa.Column("target_type", sa.String(length=40), nullable=True),
        sa.Column("target_id", sa.Uuid(), nullable=True),
        sa.Column(
            "details",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            name=op.f("fk_activity_events_actor_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["institution_id"],
            ["institutions.id"],
            name=op.f("fk_activity_events_institution_id_institutions"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_activity_events")),
    )
    op.create_index(
        op.f("ix_activity_events_actor_id"), "activity_events", ["actor_id"], unique=False
    )
    op.create_index(
        "ix_activity_events_institution_created",
        "activity_events",
        ["institution_id", "created_at"],
        unique=False,
    )


def _give_admins_an_institution() -> None:
    """Admins without an institution used to see everything; now every admin has one."""
    bind = op.get_bind()
    orphans = bind.execute(
        sa.text("SELECT count(*) FROM users WHERE role = 'admin' AND institution_id IS NULL")
    ).scalar_one()
    if not orphans:
        return
    institution_id = bind.execute(
        sa.text("SELECT id FROM institutions WHERE name = :name"), {"name": DEFAULT_INSTITUTION}
    ).scalar()
    if institution_id is None:
        institution_id = uuid.uuid4()
        bind.execute(
            sa.text("INSERT INTO institutions (id, name) VALUES (:id, :name)"),
            {"id": institution_id, "name": DEFAULT_INSTITUTION},
        )
    bind.execute(
        sa.text(
            "UPDATE users SET institution_id = :id WHERE role = 'admin' AND institution_id IS NULL"
        ),
        {"id": institution_id},
    )


def downgrade() -> None:
    op.drop_index("ix_activity_events_institution_created", table_name="activity_events")
    op.drop_index(op.f("ix_activity_events_actor_id"), table_name="activity_events")
    op.drop_table("activity_events")
    op.drop_column("institutions", "is_active")
    op.execute("DELETE FROM users WHERE role = 'platform_admin'")
    op.drop_constraint(op.f("ck_users_userrole"), "users", type_="check")
    op.alter_column(
        "users", "role", type_=sa.String(length=8), existing_type=sa.String(length=14)
    )
    op.create_check_constraint("userrole", "users", _role_check(ROLES_BEFORE))
    op.drop_column("users", "token_version")
    op.drop_column("users", "password_changed_at")
    op.drop_column("users", "last_login_at")
    op.drop_column("users", "is_active")
    op.drop_column("users", "full_name")
