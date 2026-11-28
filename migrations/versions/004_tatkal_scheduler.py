"""Tatkal scheduler extensions for Phase 05.

Revision ID: 004_tatkal_scheduler
Revises: 003_memory_layer
Create Date: 2026-11-28 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "004_tatkal_scheduler"
down_revision: str | None = "003_memory_layer"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Add Tatkal metadata and execution tracking columns to scheduled_jobs
    op.add_column(
        "scheduled_jobs",
        sa.Column("tatkal_class", sa.String(length=10), nullable=True),
    )
    op.add_column(
        "scheduled_jobs",
        sa.Column("tatkal_quota", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "scheduled_jobs",
        sa.Column("route_summary", sa.String(length=200), nullable=True),
    )
    op.add_column(
        "scheduled_jobs",
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "scheduled_jobs",
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "scheduled_jobs",
        sa.Column("error_code", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "scheduled_jobs",
        sa.Column("error_message", sa.Text(), nullable=True),
    )

    # 2. Add compound indexes for fast due-job queries and user job filtering
    op.create_index(
        "ix_scheduled_jobs_user_status",
        "scheduled_jobs",
        ["user_id", "status"],
    )
    op.create_index(
        "ix_scheduled_jobs_status_execute_at",
        "scheduled_jobs",
        ["status", "execute_at"],
    )


def downgrade() -> None:
    # 1. Drop compound indexes
    op.drop_index("ix_scheduled_jobs_status_execute_at", table_name="scheduled_jobs")
    op.drop_index("ix_scheduled_jobs_user_status", table_name="scheduled_jobs")

    # 2. Drop columns
    op.drop_column("scheduled_jobs", "error_message")
    op.drop_column("scheduled_jobs", "error_code")
    op.drop_column("scheduled_jobs", "completed_at")
    op.drop_column("scheduled_jobs", "started_at")
    op.drop_column("scheduled_jobs", "route_summary")
    op.drop_column("scheduled_jobs", "tatkal_quota")
    op.drop_column("scheduled_jobs", "tatkal_class")
