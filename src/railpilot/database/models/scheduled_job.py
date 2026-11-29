"""Scheduled job foundation model for Tatkal and booking tasks."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import GUID, Base, TimestampMixin, UUIDPrimaryKeyMixin
from railpilot.schemas.enums import JobStatus, JobType

if TYPE_CHECKING:
    from railpilot.database.models.booking import Booking
    from railpilot.database.models.browser_session import BrowserSession
    from railpilot.database.models.user import User

__all__ = ["JobStatus", "JobType", "ScheduledJob"]


class ScheduledJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Job record scheduled for execution (e.g. Tatkal preparation or execution)."""

    __tablename__ = "scheduled_jobs"

    __table_args__ = (
        Index("ix_scheduled_jobs_user_status", "user_id", "status"),
        Index("ix_scheduled_jobs_status_execute_at", "status", "execute_at"),
    )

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
        default=JobType.TATKAL_BOOKING.value,
        nullable=False,
    )
    execute_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        index=True,
        nullable=False,
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status_enum", native_enum=False),
        default=JobStatus.SCHEDULED,
        index=True,
        nullable=False,
    )

    # Tatkal and Execution Metadata (Phase 05 extensions)
    tatkal_class: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )
    tatkal_quota: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )
    route_summary: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    error_code: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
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
    browser_sessions: Mapped[list["BrowserSession"]] = relationship(
        "BrowserSession",
        back_populates="scheduled_job",
        lazy="selectin",
    )

    @property
    def scheduled_for(self) -> datetime:
        """Alias for execute_at for clean domain alignment."""
        return self.execute_at
