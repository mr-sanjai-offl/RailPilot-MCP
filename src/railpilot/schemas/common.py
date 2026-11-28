"""Common schema definitions and base models."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RailPilotBaseSchema(BaseModel):
    """Base schema with common Pydantic v2 configuration."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class TimestampedSchema(RailPilotBaseSchema):
    """Schema mixin providing created_at and updated_at attributes."""

    created_at: datetime = Field(description="Record creation timestamp")
    updated_at: datetime = Field(description="Record last modification timestamp")


class IdentifiableSchema(RailPilotBaseSchema):
    """Schema mixin providing UUID identifier."""

    id: uuid.UUID = Field(description="Unique record identifier")
