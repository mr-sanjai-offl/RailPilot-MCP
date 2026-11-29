"""Browser session model for human-in-the-loop railway booking handoffs."""

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Self

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import GUID, Base, TimestampMixin, UUIDPrimaryKeyMixin
from railpilot.exceptions import ValidationError

if TYPE_CHECKING:
    from railpilot.database.models.booking import Booking
    from railpilot.database.models.scheduled_job import ScheduledJob
    from railpilot.database.models.user import User

__all__ = ["BrowserSession", "BrowserSessionStatus"]


class BrowserSessionStatus(enum.StrEnum):
    """Deterministic lifecycle states of a browser handoff session."""

    CREATED = "CREATED"
    READY = "READY"
    USER_OPENED = "USER_OPENED"
    USER_ACTION_REQUIRED = "USER_ACTION_REQUIRED"
    COMPLETED = "COMPLETED"
    CLOSED = "CLOSED"
    EXPIRED = "EXPIRED"
    FAILED = "FAILED"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Parse and normalize browser session status string."""
        normalized = value.strip().upper()
        alias_map = {
            "CREATED": cls.CREATED,
            "READY": cls.READY,
            "USER_OPENED": cls.USER_OPENED,
            "OPENED": cls.USER_OPENED,
            "USER_ACTION_REQUIRED": cls.USER_ACTION_REQUIRED,
            "ACTION_REQUIRED": cls.USER_ACTION_REQUIRED,
            "COMPLETED": cls.COMPLETED,
            "CLOSED": cls.CLOSED,
            "EXPIRED": cls.EXPIRED,
            "FAILED": cls.FAILED,
        }
        if normalized in alias_map:
            return alias_map[normalized]
        valid_statuses = ", ".join(s.value for s in cls)
        raise ValidationError(
            f"Invalid BrowserSessionStatus '{value}'. Must be one of: {valid_statuses}"
        )


class BrowserSession(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Browser handoff session enabling user-controlled railway booking execution."""

    __tablename__ = "browser_sessions"

    __table_args__ = (
        Index("ix_browser_sessions_user_status", "user_id", "status"),
        Index("ix_browser_sessions_booking_status", "booking_id", "status"),
        Index("ix_browser_sessions_status_expires", "status", "handoff_expires_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    booking_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("bookings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    scheduled_job_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(),
        ForeignKey("scheduled_jobs.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    provider: Mapped[str] = mapped_column(
        String(50),
        default="mock",
        nullable=False,
    )
    status: Mapped[BrowserSessionStatus] = mapped_column(
        Enum(BrowserSessionStatus, name="browser_session_status_enum", native_enum=False),
        default=BrowserSessionStatus.CREATED,
        index=True,
        nullable=False,
    )
    handoff_token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    handoff_expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        index=True,
        nullable=False,
    )
    opened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_activity_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    failure_code: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    failure_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="browser_sessions",
    )
    booking: Mapped["Booking"] = relationship(
        "Booking",
        back_populates="browser_sessions",
    )
    scheduled_job: Mapped["ScheduledJob | None"] = relationship(
        "ScheduledJob",
        back_populates="browser_sessions",
    )

    @property
    def expires_at(self) -> datetime:
        """Domain property aligning with session expiration."""
        return self.handoff_expires_at

    @property
    def session_context(self) -> dict[str, Any] | None:
        """Domain property aligning with session metadata context."""
        return self.metadata_json
