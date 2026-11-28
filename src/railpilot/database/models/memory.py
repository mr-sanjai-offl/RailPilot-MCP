"""Memory database model foundation for conversational memory."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import GUID, Base, TimestampMixin, UUIDPrimaryKeyMixin, VectorType

if TYPE_CHECKING:
    from railpilot.database.models.user import User


class Memory(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Structured and conversational memory item associated with a user."""

    __tablename__ = "memories"
    __table_args__ = (
        Index("ix_memories_user_id_is_active", "user_id", "is_active"),
        Index("ix_memories_user_id_key", "user_id", "key"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    memory_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    key: Mapped[str | None] = mapped_column(
        String(100),
        index=True,
        nullable=True,
    )
    value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    normalized_value: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    importance_level: Mapped[str] = mapped_column(
        String(20),
        default="MEDIUM",
        nullable=False,
    )
    importance: Mapped[float] = mapped_column(
        Float,
        default=0.6,
        nullable=False,
    )
    source: Mapped[str] = mapped_column(
        String(50),
        default="USER_EXPLICIT",
        nullable=False,
    )
    confidence: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        index=True,
        nullable=False,
    )
    embedding: Mapped[list[float] | None] = mapped_column(
        VectorType(dim=384),
        nullable=True,
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="memories",
    )
