"""Pydantic schemas for memory management, retrieval, and token-efficient context."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import Field

from railpilot.memory.enums import MemoryImportance, MemorySource, MemoryType
from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class MemoryPreferenceInput(RailPilotBaseSchema):
    """Payload to record or update a user preference."""

    memory_type: MemoryType = Field(
        default=MemoryType.TRAVEL_PREFERENCE,
        description="Memory category classification",
    )
    key: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Logical preference identifier (e.g. 'preferred_source')",
    )
    value: str = Field(
        ...,
        min_length=1,
        description="Preference value (e.g. 'Erode', '3A', 'GENERAL')",
    )
    importance: MemoryImportance = Field(
        default=MemoryImportance.MEDIUM,
        description="Priority ranking: LOW, MEDIUM, or HIGH",
    )
    source: MemorySource = Field(
        default=MemorySource.USER_EXPLICIT,
        description="Origin attribution: USER_EXPLICIT, BOOKING_PATTERN, SYSTEM_DERIVED",
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence factor for the memory",
    )


class MemoryItemRead(IdentifiableSchema, TimestampedSchema):
    """Full representation of a stored memory item."""

    user_id: uuid.UUID
    memory_type: str
    key: str
    value: str
    normalized_value: str | None = None
    importance: float
    importance_level: str
    source: str
    confidence: float
    is_active: bool
    last_used_at: datetime | None = None


class MemorySearchResult(RailPilotBaseSchema):
    """Ranked memory search result item."""

    memory: MemoryItemRead
    relevance_score: float
    match_type: Literal["structured", "semantic"]


class MemoryContext(RailPilotBaseSchema):
    """Token-efficient formatted memory context ready for prompt injection."""

    context_text: str
    memories_count: int
    character_count: int
