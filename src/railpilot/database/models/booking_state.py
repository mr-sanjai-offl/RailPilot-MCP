"""Booking state history model capturing state transition context."""

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from railpilot.database.base import GUID, Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from railpilot.database.models.booking import Booking


class BookingState(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Immutable audit record and workflow context for a booking transition."""

    __tablename__ = "booking_states"

    booking_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("bookings.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    state: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    context: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )

    # Relationships
    booking: Mapped["Booking"] = relationship(
        "Booking",
        back_populates="states",
    )
