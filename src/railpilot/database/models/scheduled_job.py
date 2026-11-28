"""Scheduled job foundation model for Tatkal and booking tasks."""

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import GUID, Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from railpilot.database.models.booking import Booking
    from railpilot.database.models.user import User


class JobStatus(enum.StrEnum):
    """Status enum for scheduled automation jobs."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ScheduledJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Job record scheduled for execution (e.g. Tatkal preparation or execution)."""

    __tablename__ = "scheduled_jobs"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    booking_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(),
        ForeignKey("bookings.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    job_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    execute_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        index=True,
        nullable=False,
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status_enum", native_enum=False),
        default=JobStatus.PENDING,
        index=True,
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="scheduled_jobs",
    )
    booking: Mapped["Booking | None"] = relationship(
        "Booking",
        back_populates="scheduled_jobs",
    )
