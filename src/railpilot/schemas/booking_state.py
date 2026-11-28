"""Booking state transition Pydantic schemas."""

import uuid
from typing import Any

from pydantic import Field

from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class BookingStateBase(RailPilotBaseSchema):
    """Base booking state attributes."""

    state: str = Field(..., max_length=50, description="Workflow state label")
    context: dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary workflow context metadata"
    )


class BookingStateCreate(BookingStateBase):
    """Payload to record a new booking state transition."""

    booking_id: uuid.UUID = Field(description="Associated booking UUID")


class BookingStateRead(BookingStateBase, IdentifiableSchema, TimestampedSchema):
    """Booking state representation returned by API."""

    booking_id: uuid.UUID
