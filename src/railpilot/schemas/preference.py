"""Preference domain Pydantic schemas."""

import uuid

from pydantic import Field

from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class PreferenceBase(RailPilotBaseSchema):
    """Base preference fields."""

    key: str = Field(..., min_length=1, max_length=100, description="Preference key")
    value: str = Field(..., min_length=1, max_length=255, description="Preference value")


class PreferenceCreate(PreferenceBase):
    """Payload to create or set a preference."""

    user_id: uuid.UUID = Field(description="Owner user UUID")


class PreferenceUpdate(RailPilotBaseSchema):
    """Payload to update a preference."""

    value: str = Field(..., min_length=1, max_length=255, description="Updated preference value")


class PreferenceRead(PreferenceBase, IdentifiableSchema, TimestampedSchema):
    """Preference representation returned by API."""

    user_id: uuid.UUID
