"""Unit tests for Pydantic schemas validation."""

import uuid
from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from railpilot.database.models.booking import BookingStatus
from railpilot.database.models.scheduled_job import JobStatus
from railpilot.schemas import (
    BookingCreate,
    PassengerCreate,
    ScheduledJobCreate,
    SystemStatus,
    UserCreate,
)


def test_user_create_schema() -> None:
    user = UserCreate(external_user_id="user_123", display_name="Test User")
    assert user.external_user_id == "user_123"
    assert user.display_name == "Test User"


def test_passenger_schema_validation() -> None:
    # Valid passenger
    p = PassengerCreate(user_id=uuid.uuid4(), name="Rahul", age=28, gender="M")
    assert p.age == 28

    # Invalid age
    with pytest.raises(ValidationError):
        PassengerCreate(user_id=uuid.uuid4(), name="Rahul", age=200, gender="M")


def test_booking_create_schema() -> None:
    b = BookingCreate(
        user_id=uuid.uuid4(),
        journey_date=date(2026, 12, 1),
        source="NDLS",
        destination="MMCT",
        travel_class="3A",
        quota="GN",
    )
    assert b.status == BookingStatus.DRAFT
    assert b.source == "NDLS"


def test_scheduled_job_schema() -> None:
    job = ScheduledJobCreate(
        user_id=uuid.uuid4(),
        job_type="TATKAL_PREPARATION",
        execute_at=datetime.now(UTC),
    )
    assert job.status == JobStatus.PENDING
    assert job.booking_id is None


def test_system_status_schema() -> None:
    status = SystemStatus(
        service="railpilot",
        version="0.1.0",
        environment="development",
        status="ready",
    )
    assert status.status == "ready"
    assert status.service == "railpilot"
