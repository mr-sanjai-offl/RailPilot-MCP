"""Passenger domain Pydantic schemas."""

import uuid

from pydantic import Field

from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class PassengerBase(RailPilotBaseSchema):
    """Base passenger attributes."""

    name: str = Field(..., min_length=1, max_length=100, description="Full passenger name")
    age: int = Field(..., ge=1, le=125, description="Passenger age in years")
    gender: str = Field(..., min_length=1, max_length=10, description="Passenger gender (M/F/T)")


class PassengerCreate(PassengerBase):
    """Payload to add a passenger under a user."""

    user_id: uuid.UUID = Field(description="Associated user UUID")


class PassengerUpdate(RailPilotBaseSchema):
    """Payload to update passenger details."""

    name: str | None = Field(None, min_length=1, max_length=100)
    age: int | None = Field(None, ge=1, le=125)
    gender: str | None = Field(None, min_length=1, max_length=10)


class PassengerRead(PassengerBase, IdentifiableSchema, TimestampedSchema):
    """Passenger representation returned by API."""

    user_id: uuid.UUID
