"""Initial registry schema

Revision ID: 001
Revises:
Create Date: 2026-11-30
"""
import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("project_id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column(
            "status",
            sa.String(50),
            nullable=False,
            default="active",
            server_default="active",
        ),
        sa.Column(
            "created_at",
            sa.DateTime,
            nullable=False,
            default=sa.func.now(),
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime,
            nullable=False,
            default=sa.func.now(),
            server_default=sa.func.now(),
        ),
        sa.Column("config", sa.JSON, nullable=False, default={}, server_default="{}"),
        sa.CheckConstraint(
            "status IN ('active', 'archived', 'deleted')", name="ck_projects_status"
        ),
    )

    op.create_index("idx_projects_status", "projects", ["status"])


def downgrade() -> None:
    op.drop_index("idx_projects_status", table_name="projects")
    op.drop_table("projects")
