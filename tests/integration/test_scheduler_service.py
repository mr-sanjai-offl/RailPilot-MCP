"""Integration tests for TatkalSchedulerService."""

import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.booking.service import BookingService
from railpilot.config import Settings
from railpilot.database.models import User
from railpilot.database.models.booking import Booking
from railpilot.database.session import DatabaseManager
from railpilot.exceptions import ValidationError
from railpilot.railway.mock import MockRailwayProvider
from railpilot.redis import RedisManager
from railpilot.scheduler.enums import JobStatus
from railpilot.scheduler.service import TatkalSchedulerService
from railpilot.schemas.enums import BookingWorkflowState
from railpilot.services.passenger import PassengerService


async def create_test_tatkal_booking(
    session: AsyncSession,
    user_id: uuid.UUID,
    days_ahead: int = 5,
    travel_class: str = "3A",
    quota: str = "TATKAL",
    include_passengers: bool = True,
) -> Booking:
    """Helper to persist a test booking."""
    journey_date = date.today() + timedelta(days=days_ahead)
    p_ids = [str(uuid.uuid4())] if include_passengers else []
    booking = Booking(
        user_id=user_id,
        source="ED",
        destination="MAS",
        journey_date=journey_date,
        train_number="12674",
        train_name="Cheran SF Express",
        travel_class=travel_class,
        quota=quota,
        passenger_ids=p_ids,
        workflow_state=(
            BookingWorkflowState.PASSENGERS_READY
            if include_passengers
            else BookingWorkflowState.SEARCHING
        ),
    )
    session.add(booking)
    await session.commit()
    await session.refresh(booking)
    return booking


@pytest.mark.asyncio
async def test_schedule_tatkal_booking_success(
    test_settings: Settings,
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
) -> None:
    """Verify successfully scheduling a Tatkal booking with deterministic timing."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Tatkal User")
        session.add(user)
        await session.commit()
        booking = await create_test_tatkal_booking(
            session, user.id, days_ahead=5, travel_class="3A", quota="TATKAL"
        )

    passenger_service = PassengerService(test_db_manager)
    booking_service = BookingService(
        db_manager=test_db_manager,
        passenger_service=passenger_service,
        railway_provider=MockRailwayProvider(),
    )
    service = TatkalSchedulerService(
        db_manager=test_db_manager,
        redis_manager=mock_redis_manager,
        booking_service=booking_service,
        settings=test_settings,
    )

    result = await service.schedule_tatkal_booking(booking_id=booking.id, user_id=user.id)

    assert result["status"] == "ok"
    data = result["data"]
    assert data["booking_id"] == str(booking.id)
    assert data["status"] == JobStatus.SCHEDULED.value
    assert data["class"] == "3A"
    assert data["quota"] == "TATKAL"
    assert data["is_duplicate"] is False
    assert "job_id" in data


@pytest.mark.asyncio
async def test_schedule_tatkal_booking_incomplete_returns_missing(
    test_settings: Settings,
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
) -> None:
    """An incomplete booking returns missing fields status."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Incomplete User")
        session.add(user)
        await session.commit()
        booking = await create_test_tatkal_booking(
            session, user.id, days_ahead=5, include_passengers=False
        )

    service = TatkalSchedulerService(
        db_manager=test_db_manager,
        redis_manager=mock_redis_manager,
        settings=test_settings,
    )

    result = await service.schedule_tatkal_booking(booking_id=booking.id, user_id=user.id)
    assert result["status"] == "incomplete"
    assert "passengers" in result["missing"]


@pytest.mark.asyncio
async def test_schedule_tatkal_booking_non_tatkal_quota_raises(
    test_settings: Settings,
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
) -> None:
    """Scheduling a booking with non-Tatkal quota raises ValidationError."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="General User")
        session.add(user)
        await session.commit()
        booking = await create_test_tatkal_booking(session, user.id, days_ahead=5, quota="GENERAL")

    service = TatkalSchedulerService(
        db_manager=test_db_manager,
        redis_manager=mock_redis_manager,
        settings=test_settings,
    )

    with pytest.raises(ValidationError) as exc_info:
        await service.schedule_tatkal_booking(booking_id=booking.id, user_id=user.id)
    assert "Booking quota must be TATKAL" in str(exc_info.value)


@pytest.mark.asyncio
async def test_schedule_tatkal_booking_duplicate_returns_existing(
    test_settings: Settings,
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
) -> None:
    """Scheduling the same booking twice returns the existing active job."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Duplicate User")
        session.add(user)
        await session.commit()
        booking = await create_test_tatkal_booking(session, user.id, days_ahead=5)

    service = TatkalSchedulerService(
        db_manager=test_db_manager,
        redis_manager=mock_redis_manager,
        settings=test_settings,
    )

    # First call creates
    first = await service.schedule_tatkal_booking(booking_id=booking.id, user_id=user.id)
    assert first["status"] == "ok"
    assert first["data"]["is_duplicate"] is False
    job_id = first["data"]["job_id"]

    # Second call returns existing
    second = await service.schedule_tatkal_booking(booking_id=booking.id, user_id=user.id)
    assert second["status"] == "ok"
    assert second["data"]["is_duplicate"] is True
    assert second["data"]["job_id"] == job_id


@pytest.mark.asyncio
async def test_get_and_cancel_scheduled_job(
    test_settings: Settings,
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
) -> None:
    """Verify retrieving and cancelling an active scheduled job."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Cancel User")
        session.add(user)
        await session.commit()
        booking = await create_test_tatkal_booking(session, user.id, days_ahead=5)

    service = TatkalSchedulerService(
        db_manager=test_db_manager,
        redis_manager=mock_redis_manager,
        settings=test_settings,
    )

    scheduled = await service.schedule_tatkal_booking(booking_id=booking.id, user_id=user.id)
    job_id = uuid.UUID(scheduled["data"]["job_id"])

    # Retrieve single job
    job_read = await service.get_scheduled_job(job_id=job_id, user_id=user.id)
    assert job_read.id == job_id
    assert job_read.status == JobStatus.SCHEDULED

    # List jobs for user
    jobs_list = await service.get_scheduled_jobs(user_id=user.id)
    assert len(jobs_list) >= 1
    assert any(j.id == job_id for j in jobs_list)

    # Cancel job
    cancel_res = await service.cancel_scheduled_job(job_id=job_id, user_id=user.id)
    assert cancel_res["status"] == "ok"
    assert cancel_res["data"]["cancelled"] is True

    # Trying to cancel again raises ValidationError (terminal state)
    with pytest.raises(ValidationError):
        await service.cancel_scheduled_job(job_id=job_id, user_id=user.id)


@pytest.mark.asyncio
async def test_execute_job_advances_to_user_action_required(
    test_settings: Settings,
    test_db_manager: DatabaseManager,
    mock_redis_manager: RedisManager,
) -> None:
    """Verify job execution transitions through PREPARING to USER_ACTION_REQUIRED."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Execute User")
        session.add(user)
        await session.commit()
        booking = await create_test_tatkal_booking(session, user.id, days_ahead=3)

    passenger_service = PassengerService(test_db_manager)
    booking_service = BookingService(
        db_manager=test_db_manager,
        passenger_service=passenger_service,
        railway_provider=MockRailwayProvider(),
    )
    service = TatkalSchedulerService(
        db_manager=test_db_manager,
        redis_manager=mock_redis_manager,
        booking_service=booking_service,
        settings=test_settings,
    )

    scheduled = await service.schedule_tatkal_booking(booking_id=booking.id, user_id=user.id)
    job_id = uuid.UUID(scheduled["data"]["job_id"])

    success = await service.execute_job(job_id)
    assert success is True

    # Verify final state is USER_ACTION_REQUIRED (human in the loop!)
    job_after = await service.get_scheduled_job(job_id=job_id, user_id=user.id)
    assert job_after.status == JobStatus.USER_ACTION_REQUIRED
