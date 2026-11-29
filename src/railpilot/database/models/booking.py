"""Booking database model."""

import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Date, Enum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import GUID, Base, TimestampMixin, UUIDPrimaryKeyMixin
from railpilot.schemas.enums import BookingStatus, BookingWorkflowState

if TYPE_CHECKING:
    from railpilot.database.models.booking_state import BookingState
    from railpilot.database.models.browser_session import BrowserSession
    from railpilot.database.models.scheduled_job import ScheduledJob
    from railpilot.database.models.user import User

__all__ = ["Booking", "BookingStatus"]


class Booking(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Booking entity capturing intent, parameters, and status."""

    __tablename__ = "bookings"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    journey_date: Mapped[date] = mapped_column(
        Date,
        index=True,
        nullable=False,
    )
    source: Mapped[str] = mapped_column(
        String(50),  # Station code or name
        nullable=False,
    )
    destination: Mapped[str] = mapped_column(
        String(50),  # Station code or name
        nullable=False,
    )
    travel_class: Mapped[str] = mapped_column(
        String(10),  # e.g. 1A, 2A, 3A, 3E, SL, CC
        nullable=False,
    )
    quota: Mapped[str] = mapped_column(
        String(20),  # GN, TQ (Tatkal), PT (Premium Tatkal), LD (Ladies), etc.
        default="GN",
        nullable=False,
    )
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status_enum", native_enum=False),
        default=BookingStatus.DRAFT,
        nullable=False,
        index=True,
    )
    workflow_state: Mapped[BookingWorkflowState] = mapped_column(
        Enum(BookingWorkflowState, name="booking_workflow_state_enum", native_enum=False),
        default=BookingWorkflowState.IDLE,
        nullable=False,
        index=True,
    )
    train_number: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )
    train_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    fare: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    passenger_ids: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="bookings",
    )
    states: Mapped[list["BookingState"]] = relationship(
        "BookingState",
        back_populates="booking",
        cascade="all, delete-orphan",
        order_by="BookingState.created_at.desc()",
        lazy="selectin",
    )
    scheduled_jobs: Mapped[list["ScheduledJob"]] = relationship(
        "ScheduledJob",
        back_populates="booking",
        lazy="selectin",
    )
    browser_sessions: Mapped[list["BrowserSession"]] = relationship(
        "BrowserSession",
        back_populates="booking",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
