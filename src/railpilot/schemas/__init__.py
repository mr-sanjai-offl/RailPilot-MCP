"""Pydantic schemas registry."""

from railpilot.schemas.booking import BookingCreate, BookingRead, BookingUpdate
from railpilot.schemas.booking_state import BookingStateCreate, BookingStateRead
from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema
from railpilot.schemas.enums import (
    AvailabilityStatus,
    BookingStatus,
    BookingWorkflowState,
    Quota,
    TravelClass,
)
from railpilot.schemas.memory import MemoryCreate, MemoryRead, MemoryUpdate
from railpilot.schemas.passenger import PassengerCreate, PassengerRead, PassengerUpdate
from railpilot.schemas.preference import PreferenceCreate, PreferenceRead, PreferenceUpdate
from railpilot.schemas.scheduled_job import ScheduledJobCreate, ScheduledJobRead, ScheduledJobUpdate
from railpilot.schemas.status import (
    DependencyStatus,
    HealthResponse,
    ReadinessResponse,
    SystemStatus,
)
from railpilot.schemas.user import UserCreate, UserRead, UserUpdate

__all__ = [
    "AvailabilityStatus",
    "BookingCreate",
    "BookingRead",
    "BookingStateCreate",
    "BookingStateRead",
    "BookingStatus",
    "BookingUpdate",
    "BookingWorkflowState",
    "DependencyStatus",
    "HealthResponse",
    "IdentifiableSchema",
    "MemoryCreate",
    "MemoryRead",
    "MemoryUpdate",
    "PassengerCreate",
    "PassengerRead",
    "PassengerUpdate",
    "PreferenceCreate",
    "PreferenceRead",
    "PreferenceUpdate",
    "Quota",
    "RailPilotBaseSchema",
    "ReadinessResponse",
    "ScheduledJobCreate",
    "ScheduledJobRead",
    "ScheduledJobUpdate",
    "SystemStatus",
    "TimestampedSchema",
    "TravelClass",
    "UserCreate",
    "UserRead",
    "UserUpdate",
]
