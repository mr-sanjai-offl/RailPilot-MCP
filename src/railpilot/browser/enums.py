"""Domain enums for browser session handoff and completion states."""

import enum
from typing import Self

from railpilot.database.models.browser_session import BrowserSessionStatus
from railpilot.exceptions import ValidationError

__all__ = ["BrowserHandoffResult", "BrowserSessionStatus"]


class BrowserHandoffResult(enum.StrEnum):
    """User-reported railway booking transaction outcome."""

    BOOKING_SUBMITTED = "BOOKING_SUBMITTED"
    BOOKING_NOT_COMPLETED = "BOOKING_NOT_COMPLETED"
    USER_CANCELLED = "USER_CANCELLED"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Parse and normalize handoff completion result."""
        normalized = value.strip().upper()
        alias_map = {
            "BOOKING_SUBMITTED": cls.BOOKING_SUBMITTED,
            "SUBMITTED": cls.BOOKING_SUBMITTED,
            "SUCCESS": cls.BOOKING_SUBMITTED,
            "BOOKING_NOT_COMPLETED": cls.BOOKING_NOT_COMPLETED,
            "NOT_COMPLETED": cls.BOOKING_NOT_COMPLETED,
            "FAILED": cls.BOOKING_NOT_COMPLETED,
            "USER_CANCELLED": cls.USER_CANCELLED,
            "CANCELLED": cls.USER_CANCELLED,
            "CANCELED": cls.USER_CANCELLED,
            "UNKNOWN": cls.UNKNOWN,
        }
        if normalized in alias_map:
            return alias_map[normalized]
        valid_results = ", ".join(r.value for r in cls)
        raise ValidationError(
            f"Invalid BrowserHandoffResult '{value}'. Must be one of: {valid_results}"
        )
