"""Browser handoff sessions schema for Phase 06.

Revision ID: 005_browser_sessions
Revises: 004_tatkal_scheduler
Create Date: 2026-11-29 19:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "005_browser_sessions"
down_revision: str | None = "004_tatkal_scheduler"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "browser_sessions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("booking_id", sa.UUID(), nullable=False),
        sa.Column("scheduled_job_id", sa.UUID(), nullable=True),
        sa.Column("provider", sa.String(length=50), server_default="mock", nullable=False),
        sa.Column("status", sa.String(length=50), server_default="CREATED", nullable=False),
        sa.Column("handoff_token_hash", sa.String(length=64), nullable=False),
        sa.Column("handoff_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failure_code", sa.String(length=50), nullable=True),
        sa.Column("failure_message", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scheduled_job_id"], ["scheduled_jobs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index("ix_browser_sessions_user_id", "browser_sessions", ["user_id"])
    op.create_index("ix_browser_sessions_booking_id", "browser_sessions", ["booking_id"])
    op.create_index(
        "ix_browser_sessions_scheduled_job_id", "browser_sessions", ["scheduled_job_id"]
    )
    op.create_index(
        "ix_browser_sessions_user_status",
        "browser_sessions",
        ["user_id", "status"],
    )
    op.create_index(
        "ix_browser_sessions_booking_status",
        "browser_sessions",
        ["booking_id", "status"],
    )
    op.create_index(
        "ix_browser_sessions_status_expires",
        "browser_sessions",
        ["status", "handoff_expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_browser_sessions_status_expires", table_name="browser_sessions")
    op.drop_index("ix_browser_sessions_booking_status", table_name="browser_sessions")
    op.drop_index("ix_browser_sessions_user_status", table_name="browser_sessions")
    op.drop_index("ix_browser_sessions_scheduled_job_id", table_name="browser_sessions")
    op.drop_index("ix_browser_sessions_booking_id", table_name="browser_sessions")
    op.drop_index("ix_browser_sessions_user_id", table_name="browser_sessions")
    op.drop_table("browser_sessions")
