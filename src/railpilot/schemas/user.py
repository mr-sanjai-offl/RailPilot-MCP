"""User domain Pydantic schemas."""

from pydantic import Field

from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class UserBase(RailPilotBaseSchema):
    """Base user fields."""

    external_user_id: str = Field(..., max_length=255, description="Unique external user/chat ID")
    display_name: str | None = Field(None, max_length=255, description="User friendly display name")


class UserCreate(UserBase):
    """Payload to register a new user."""


class UserUpdate(RailPilotBaseSchema):
    """Payload to update an existing user."""

    display_name: str | None = Field(None, max_length=255, description="Updated display name")


class UserRead(UserBase, IdentifiableSchema, TimestampedSchema):
    """User representation returned by API."""
