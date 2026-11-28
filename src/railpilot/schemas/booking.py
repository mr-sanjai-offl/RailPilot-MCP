"""Booking domain Pydantic schemas."""

import uuid
from datetime import date

from pydantic import Field

from railpilot.database.models.booking import BookingStatus
from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class BookingBase(RailPilotBaseSchema):
    """Base fields representing a train booking intent."""

    journey_date: date = Field(description="Date of the train journey")
    source: str = Field(..., min_length=2, max_length=50, description="Origin station code or name")
    destination: str = Field(
        ..., min_length=2, max_length=50, description="Destination station code or name"
    )
    travel_class: str = Field(
        ..., min_length=1, max_length=10, description="Travel class (e.g. 2A, 3A, SL)"
    )
    quota: str = Field(default="GN", max_length=20, description="Booking quota (e.g. GN, TQ)")


class BookingCreate(BookingBase):
    """Payload to initiate a new booking record."""

    user_id: uuid.UUID = Field(description="Owner user UUID")
    status: BookingStatus = Field(default=BookingStatus.DRAFT, description="Initial booking status")


class BookingUpdate(RailPilotBaseSchema):
    """Payload to update an existing booking."""

    journey_date: date | None = None
    source: str | None = None
    destination: str | None = None
    travel_class: str | None = None
    quota: str | None = None
    status: BookingStatus | None = None


class BookingRead(BookingBase, IdentifiableSchema, TimestampedSchema):
    """Booking entity returned by API."""

    user_id: uuid.UUID
    status: BookingStatus
