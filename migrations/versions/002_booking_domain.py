"""Booking domain extensions for Phase 02.

Revision ID: 002_booking_domain
Revises: 001_initial
Create Date: 2026-11-28 09:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002_booking_domain"
down_revision: str | None = "001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "bookings",
        sa.Column(
            "workflow_state",
            sa.String(length=50),
            server_default="IDLE",
            nullable=False,
        ),
    )
    op.create_index(
        "ix_bookings_workflow_state",
        "bookings",
        ["workflow_state"],
    )
    op.add_column(
        "bookings",
        sa.Column("train_number", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "bookings",
        sa.Column("train_name", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "bookings",
        sa.Column("fare", sa.Float(), nullable=True),
    )
    op.add_column(
        "bookings",
        sa.Column(
            "passenger_ids",
            sa.JSON(),
            server_default="[]",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_index("ix_bookings_workflow_state", table_name="bookings")
    op.drop_column("bookings", "passenger_ids")
    op.drop_column("bookings", "fare")
    op.drop_column("bookings", "train_name")
    op.drop_column("bookings", "train_number")
    op.drop_column("bookings", "workflow_state")
