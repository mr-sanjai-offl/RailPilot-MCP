"""Memory domain enums for taxonomy, sources, and importance levels."""

import enum
from typing import Self

from railpilot.exceptions import ValidationError


class MemoryType(enum.StrEnum):
    """Controlled taxonomy of allowed user preference memory categories."""

    TRAVEL_PREFERENCE = "TRAVEL_PREFERENCE"
    PASSENGER_PREFERENCE = "PASSENGER_PREFERENCE"
    BOOKING_PREFERENCE = "BOOKING_PREFERENCE"
    STATION_PREFERENCE = "STATION_PREFERENCE"
    CLASS_PREFERENCE = "CLASS_PREFERENCE"
    QUOTA_PREFERENCE = "QUOTA_PREFERENCE"
    GENERAL_PREFERENCE = "GENERAL_PREFERENCE"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Parse and normalize memory type string."""
        normalized = value.strip().upper()
        alias_map = {
            "TRAVEL": cls.TRAVEL_PREFERENCE,
            "TRAVEL_PREFERENCE": cls.TRAVEL_PREFERENCE,
            "PASSENGER": cls.PASSENGER_PREFERENCE,
            "PASSENGER_PREFERENCE": cls.PASSENGER_PREFERENCE,
            "BOOKING": cls.BOOKING_PREFERENCE,
            "BOOKING_PREFERENCE": cls.BOOKING_PREFERENCE,
            "STATION": cls.STATION_PREFERENCE,
            "STATION_PREFERENCE": cls.STATION_PREFERENCE,
            "CLASS": cls.CLASS_PREFERENCE,
            "CLASS_PREFERENCE": cls.CLASS_PREFERENCE,
            "QUOTA": cls.QUOTA_PREFERENCE,
            "QUOTA_PREFERENCE": cls.QUOTA_PREFERENCE,
            "GENERAL": cls.GENERAL_PREFERENCE,
            "GENERAL_PREFERENCE": cls.GENERAL_PREFERENCE,
        }
        if normalized in alias_map:
            return alias_map[normalized]
        valid_types = ", ".join(t.value for t in cls)
        raise ValidationError(f"Invalid memory_type '{value}'. Must be one of: {valid_types}")


class MemorySource(enum.StrEnum):
    """Origin tracking for memory creation."""

    USER_EXPLICIT = "USER_EXPLICIT"
    BOOKING_PATTERN = "BOOKING_PATTERN"
    SYSTEM_DERIVED = "SYSTEM_DERIVED"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Parse and normalize memory source string."""
        normalized = value.strip().upper()
        for source in cls:
            if source.value == normalized:
                return source
        return cls.USER_EXPLICIT


class MemoryImportance(enum.StrEnum):
    """Deterministic priority levels for memory ranking."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Parse and normalize importance level."""
        normalized = value.strip().upper()
        for level in cls:
            if level.value == normalized:
                return level
        return cls.MEDIUM

    def to_weight(self) -> float:
        """Convert categorical importance to a numeric weight between 0.0 and 1.0."""
        match self:
            case MemoryImportance.HIGH:
                return 1.0
            case MemoryImportance.MEDIUM:
                return 0.6
            case MemoryImportance.LOW:
                return 0.3
