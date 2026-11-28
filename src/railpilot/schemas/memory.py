"""Memory domain Pydantic schemas."""

import uuid
from datetime import datetime

from pydantic import Field

from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class MemoryBase(RailPilotBaseSchema):
    """Base fields for conversational memory."""

    memory_type: str = Field(..., max_length=50, description="Memory classification")
    content: str = Field(..., min_length=1, description="Raw memory text content")
    importance: float = Field(default=0.5, ge=0.0, le=1.0, description="Relative priority score")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confidence rating")
    expires_at: datetime | None = Field(None, description="Optional TTL expiration timestamp")


class MemoryCreate(MemoryBase):
    """Payload to store a new memory."""

    user_id: uuid.UUID = Field(description="Associated user UUID")


class MemoryUpdate(RailPilotBaseSchema):
    """Payload to update an existing memory."""

    content: str | None = None
    importance: float | None = Field(None, ge=0.0, le=1.0)
    confidence: float | None = Field(None, ge=0.0, le=1.0)
    last_used_at: datetime | None = None
    expires_at: datetime | None = None


class MemoryRead(MemoryBase, IdentifiableSchema, TimestampedSchema):
    """Memory representation returned by API."""

    user_id: uuid.UUID
    last_used_at: datetime | None
