"""Booking database model."""

import enum
import uuid
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import GUID, Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from railpilot.database.models.booking_state import BookingState
    from railpilot.database.models.scheduled_job import ScheduledJob
    from railpilot.database.models.user import User


class BookingStatus(enum.StrEnum):
    """Lifecycle states of a booking transaction."""

    DRAFT = "DRAFT"
    PREPARING = "PREPARING"
    READY = "READY"
    USER_CONFIRMED = "USER_CONFIRMED"
    HANDED_OFF = "HANDED_OFF"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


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
