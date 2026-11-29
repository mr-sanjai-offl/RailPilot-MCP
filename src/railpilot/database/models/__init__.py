"""SQLAlchemy models registry."""

from railpilot.database.base import Base
from railpilot.database.models.booking import Booking, BookingStatus
from railpilot.database.models.booking_state import BookingState
from railpilot.database.models.browser_session import BrowserSession, BrowserSessionStatus
from railpilot.database.models.memory import Memory
from railpilot.database.models.passenger import Passenger
from railpilot.database.models.preference import Preference
from railpilot.database.models.scheduled_job import JobStatus, JobType, ScheduledJob
from railpilot.database.models.user import User

__all__ = [
    "Base",
    "Booking",
    "BookingState",
    "BookingStatus",
    "BrowserSession",
    "BrowserSessionStatus",
    "JobStatus",
    "JobType",
    "Memory",
    "Passenger",
    "Preference",
    "ScheduledJob",
    "User",
]
