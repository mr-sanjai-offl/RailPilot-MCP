"""Domain enums for railway travel classes, quotas, availability, and workflow states."""

import enum
from typing import Self

from railpilot.exceptions import ValidationError


class TravelClass(enum.StrEnum):
    """Supported Indian Railway travel classes."""

    CLASS_1A = "1A"
    CLASS_2A = "2A"
    CLASS_3A = "3A"
    CLASS_SL = "SL"
    CLASS_CC = "CC"
    CLASS_2S = "2S"
    CLASS_3E = "3E"
    CLASS_EC = "EC"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Normalize and parse a travel class string."""
        normalized = value.strip().upper()
        alias_map = {
            "1A": cls.CLASS_1A,
            "FIRST AC": cls.CLASS_1A,
            "1AC": cls.CLASS_1A,
            "2A": cls.CLASS_2A,
            "SECOND AC": cls.CLASS_2A,
            "2AC": cls.CLASS_2A,
            "3A": cls.CLASS_3A,
            "THIRD AC": cls.CLASS_3A,
            "3AC": cls.CLASS_3A,
            "SL": cls.CLASS_SL,
            "SLEEPER": cls.CLASS_SL,
            "CC": cls.CLASS_CC,
            "CHAIR CAR": cls.CLASS_CC,
            "AC CHAIR CAR": cls.CLASS_CC,
            "2S": cls.CLASS_2S,
            "SECOND SITTING": cls.CLASS_2S,
            "3E": cls.CLASS_3E,
            "3 AC ECONOMY": cls.CLASS_3E,
            "3 ECONOMY": cls.CLASS_3E,
            "EC": cls.CLASS_EC,
            "EXECUTIVE": cls.CLASS_EC,
            "EXECUTIVE CHAIR CAR": cls.CLASS_EC,
        }
        if normalized in alias_map:
            return alias_map[normalized]
        valid_classes = ", ".join(c.value for c in cls)
        raise ValidationError(
            f"Unsupported travel class '{value}'. Must be one of: {valid_classes}"
        )


class Quota(enum.StrEnum):
    """Supported booking quotas."""

    GENERAL = "GENERAL"
    TATKAL = "TATKAL"
    PREMIUM_TATKAL = "PREMIUM_TATKAL"
    LADIES = "LADIES"
    SENIOR_CITIZEN = "SENIOR_CITIZEN"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Normalize and parse a quota string."""
        normalized = value.strip().upper()
        alias_map = {
            "GN": cls.GENERAL,
            "GENERAL": cls.GENERAL,
            "TQ": cls.TATKAL,
            "TATKAL": cls.TATKAL,
            "PT": cls.PREMIUM_TATKAL,
            "PREMIUM TATKAL": cls.PREMIUM_TATKAL,
            "PREMIUM_TATKAL": cls.PREMIUM_TATKAL,
            "LD": cls.LADIES,
            "LADIES": cls.LADIES,
            "SS": cls.SENIOR_CITIZEN,
            "SENIOR CITIZEN": cls.SENIOR_CITIZEN,
            "SENIOR_CITIZEN": cls.SENIOR_CITIZEN,
        }
        if normalized in alias_map:
            return alias_map[normalized]
        valid_quotas = ", ".join(q.value for q in cls)
        raise ValidationError(f"Unsupported quota '{value}'. Must be one of: {valid_quotas}")


class AvailabilityStatus(enum.StrEnum):
    """Ticket availability status."""

    AVAILABLE = "AVAILABLE"
    RAC = "RAC"
    WAITLIST = "WAITLIST"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    UNKNOWN = "UNKNOWN"


class BookingStatus(enum.StrEnum):
    """Lifecycle states of a booking transaction."""

    DRAFT = "DRAFT"
    PREPARING = "PREPARING"
    READY = "READY"
    USER_CONFIRMED = "USER_CONFIRMED"
    HANDED_OFF = "HANDED_OFF"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class BookingWorkflowState(enum.StrEnum):
    """Deterministic booking workflow states for the state machine."""

    IDLE = "IDLE"
    COLLECTING_DETAILS = "COLLECTING_DETAILS"
    DETAILS_COMPLETE = "DETAILS_COMPLETE"
    SEARCHING = "SEARCHING"
    TRAIN_SELECTED = "TRAIN_SELECTED"
    PASSENGERS_READY = "PASSENGERS_READY"
    REVIEW = "REVIEW"
    USER_CONFIRMED = "USER_CONFIRMED"
    BOOKING_HANDOFF = "BOOKING_HANDOFF"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class JobStatus(enum.StrEnum):
    """Lifecycle status of a scheduled automation job."""

    PENDING = "PENDING"
    SCHEDULED = "SCHEDULED"
    PREPARING = "PREPARING"
    READY_FOR_HANDOFF = "READY_FOR_HANDOFF"
    USER_ACTION_REQUIRED = "USER_ACTION_REQUIRED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Parse string to JobStatus."""
        try:
            return cls(value.strip().upper())
        except ValueError as err:
            raise ValidationError(f"Invalid JobStatus: '{value}'") from err


class JobType(enum.StrEnum):
    """Job classification type."""

    TATKAL_BOOKING = "TATKAL_BOOKING"
    REGULAR_BOOKING = "REGULAR_BOOKING"
