"""Memory layer extensions and pgvector support for Phase 04.

Revision ID: 003_memory_layer
Revises: 002_booking_domain
Create Date: 2026-11-28 11:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

try:
    from pgvector.sqlalchemy import Vector

    PGVECTOR_AVAILABLE = True
except ImportError:
    PGVECTOR_AVAILABLE = False

# revision identifiers, used by Alembic.
revision: str = "003_memory_layer"
down_revision: str | None = "002_booking_domain"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Add structured preference fields to memories
    op.add_column(
        "memories",
        sa.Column("key", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "memories",
        sa.Column("value", sa.Text(), nullable=True),
    )
    op.add_column(
        "memories",
        sa.Column("normalized_value", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "memories",
        sa.Column(
            "importance_level",
            sa.String(length=20),
            server_default="MEDIUM",
            nullable=False,
        ),
    )
    op.add_column(
        "memories",
        sa.Column(
            "source",
            sa.String(length=50),
            server_default="USER_EXPLICIT",
            nullable=False,
        ),
    )
    op.add_column(
        "memories",
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
    )

    # 2. Add pgvector column if supported
    bind = op.get_bind()
    if bind.dialect.name == "postgresql" and PGVECTOR_AVAILABLE:
        op.add_column(
            "memories",
            sa.Column("embedding", Vector(384), nullable=True),
        )
    else:
        op.add_column(
            "memories",
            sa.Column("embedding", sa.JSON(), nullable=True),
        )

    # 3. Create indexes
    op.create_index("ix_memories_key", "memories", ["key"])
    op.create_index("ix_memories_is_active", "memories", ["is_active"])
    op.create_index(
        "ix_memories_user_id_is_active",
        "memories",
        ["user_id", "is_active"],
    )
    op.create_index(
        "ix_memories_user_id_key",
        "memories",
        ["user_id", "key"],
    )


def downgrade() -> None:
    op.drop_index("ix_memories_user_id_key", table_name="memories")
    op.drop_index("ix_memories_user_id_is_active", table_name="memories")
    op.drop_index("ix_memories_is_active", table_name="memories")
    op.drop_index("ix_memories_key", table_name="memories")

    op.drop_column("memories", "embedding")
    op.drop_column("memories", "is_active")
    op.drop_column("memories", "source")
    op.drop_column("memories", "importance_level")
    op.drop_column("memories", "normalized_value")
    op.drop_column("memories", "value")
    op.drop_column("memories", "key")
