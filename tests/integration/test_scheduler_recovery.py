"""Integration tests for Scheduler restart recovery manager."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from railpilot.database.models import User
from railpilot.database.models.booking import Booking
from railpilot.database.models.scheduled_job import ScheduledJob
from railpilot.database.session import DatabaseManager
from railpilot.scheduler.enums import JobStatus, JobType
from railpilot.scheduler.recovery import RecoveryManager
from railpilot.scheduler.timing import FrozenClock
from railpilot.schemas.enums import BookingWorkflowState


@pytest.mark.asyncio
async def test_recovery_missed_jobs_future_journey(
    test_db_manager: DatabaseManager,
) -> None:
    """A job whose opening passed during downtime for a future journey is recovered to USER_ACTION_REQUIRED."""
    freeze_time = datetime(2026, 4, 10, 10, 30, 0, tzinfo=UTC)
    clock = FrozenClock(freeze_time)

    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Recovery User 1")
        session.add(user)
        await session.flush()

        # Journey date is tomorrow (future)
        journey_date = date(2026, 4, 11)
        booking = Booking(
            user_id=user.id,
            source="ED",
            destination="MAS",
            journey_date=journey_date,
            train_number="12674",
            travel_class="3A",
            quota="TATKAL",
            passenger_ids=[str(uuid.uuid4())],
            workflow_state=BookingWorkflowState.TRAIN_SELECTED,
        )
        session.add(booking)
        await session.flush()

        # Scheduled execute_at was 30 minutes ago (10:00 UTC)
        job = ScheduledJob(
            user_id=user.id,
            booking_id=booking.id,
            job_type=JobType.TATKAL_BOOKING.value,
            status=JobStatus.SCHEDULED.value,
            execute_at=freeze_time - timedelta(minutes=30),
            tatkal_class="3A",
            tatkal_quota="TATKAL",
        )
        session.add(job)
        await session.commit()
        job_id = job.id

    recovery = RecoveryManager(db_manager=test_db_manager, clock=clock)
    stats = await recovery.recover_missed_jobs()

    assert stats["recovered"] == 1
    assert stats["expired"] == 0
    assert stats["failed"] == 0

    # Verify job status in DB is now USER_ACTION_REQUIRED
    async with test_db_manager.session() as session:
        job_updated = await session.get(ScheduledJob, job_id)
        assert job_updated is not None
        assert job_updated.status == JobStatus.USER_ACTION_REQUIRED


@pytest.mark.asyncio
async def test_recovery_missed_jobs_past_journey_expires(
    test_db_manager: DatabaseManager,
) -> None:
    """A job whose journey date is in the past transitions to EXPIRED."""
    freeze_time = datetime(2026, 4, 15, 12, 0, 0, tzinfo=UTC)
    clock = FrozenClock(freeze_time)

    async with test_db_manager.session() as session:
        user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Recovery User 2")
        session.add(user)
        await session.flush()

        # Journey date was yesterday (2026-04-14)
        journey_date = date(2026, 4, 14)
        booking = Booking(
            user_id=user.id,
            source="ED",
            destination="MAS",
            journey_date=journey_date,
            train_number="12674",
            travel_class="SL",
            quota="TATKAL",
            passenger_ids=[str(uuid.uuid4())],
            workflow_state=BookingWorkflowState.TRAIN_SELECTED,
        )
        session.add(booking)
        await session.flush()

        # Scheduled 2 days ago
        job = ScheduledJob(
            user_id=user.id,
            booking_id=booking.id,
            job_type=JobType.TATKAL_BOOKING.value,
            status=JobStatus.SCHEDULED.value,
            execute_at=freeze_time - timedelta(days=2),
            tatkal_class="SL",
            tatkal_quota="TATKAL",
        )
        session.add(job)
        await session.commit()
        job_id = job.id

    recovery = RecoveryManager(db_manager=test_db_manager, clock=clock)
    stats = await recovery.recover_missed_jobs()

    assert stats["recovered"] == 0
    assert stats["expired"] == 1
    assert stats["failed"] == 0

    async with test_db_manager.session() as session:
        job_updated = await session.get(ScheduledJob, job_id)
        assert job_updated is not None
        assert job_updated.status == JobStatus.EXPIRED
        assert job_updated.error_code == "JOURNEY_DATE_PASSED"
