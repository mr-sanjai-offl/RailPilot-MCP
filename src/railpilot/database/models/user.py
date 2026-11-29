"""User database model."""

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from railpilot.database.models.booking import Booking
    from railpilot.database.models.browser_session import BrowserSession
    from railpilot.database.models.memory import Memory
    from railpilot.database.models.passenger import Passenger
    from railpilot.database.models.preference import Preference
    from railpilot.database.models.scheduled_job import ScheduledJob


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """User entity representing a chat / platform user."""

    __tablename__ = "users"

    external_user_id: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    display_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # Relationships
    passengers: Mapped[list["Passenger"]] = relationship(
        "Passenger",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    bookings: Mapped[list["Booking"]] = relationship(
        "Booking",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    preferences: Mapped[list["Preference"]] = relationship(
        "Preference",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    scheduled_jobs: Mapped[list["ScheduledJob"]] = relationship(
        "ScheduledJob",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    memories: Mapped[list["Memory"]] = relationship(
        "Memory",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    browser_sessions: Mapped[list["BrowserSession"]] = relationship(
        "BrowserSession",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
