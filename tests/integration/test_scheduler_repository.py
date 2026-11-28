"""Integration tests for ScheduledJobRepository."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models import User
from railpilot.exceptions import JobNotFoundError, UnauthorizedResourceError
from railpilot.scheduler.enums import JobStatus, JobType
from railpilot.scheduler.repository import ScheduledJobRepository


@pytest.mark.asyncio
async def test_repository_create_and_get_job(db_session: AsyncSession) -> None:
    """Verify creating and retrieving a scheduled job."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Scheduler User")
    db_session.add(user)
    await db_session.flush()

    repo = ScheduledJobRepository(db_session)
    booking_id = uuid.uuid4()
    execute_at = datetime.now(UTC) + timedelta(hours=2)

    job = await repo.create_job(
        user_id=user.id,
        booking_id=booking_id,
        job_type=JobType.TATKAL_BOOKING,
        execute_at=execute_at,
        tatkal_class="3A",
        tatkal_quota="TQ",
        route_summary="12674 Cheran SF Exp (ED -> MAS)",
    )

    assert job.id is not None
    assert job.user_id == user.id
    assert job.booking_id == booking_id
    assert job.job_type == JobType.TATKAL_BOOKING.value
    assert job.status == JobStatus.SCHEDULED.value
    assert job.tatkal_class == "3A"
    assert job.tatkal_quota == "TQ"
    assert job.route_summary == "12674 Cheran SF Exp (ED -> MAS)"

    # Retrieve by id and user
    fetched = await repo.get_by_id_and_user(job.id, user.id)
    assert fetched.id == job.id
    assert fetched.user_id == user.id


@pytest.mark.asyncio
async def test_repository_user_isolation(db_session: AsyncSession) -> None:
    """Verify accessing another user's job raises UnauthorizedResourceError."""
    user_a = User(external_user_id=f"user_a_{uuid.uuid4()}", display_name="User A")
    user_b = User(external_user_id=f"user_b_{uuid.uuid4()}", display_name="User B")
    db_session.add_all([user_a, user_b])
    await db_session.flush()

    repo = ScheduledJobRepository(db_session)
    job = await repo.create_job(
        user_id=user_a.id,
        booking_id=uuid.uuid4(),
        job_type=JobType.TATKAL_BOOKING,
        execute_at=datetime.now(UTC) + timedelta(hours=1),
    )

    # User B cannot access User A's job
    with pytest.raises(UnauthorizedResourceError):
        await repo.get_by_id_and_user(job.id, user_b.id)

    # Non-existent job raises JobNotFoundError
    with pytest.raises(JobNotFoundError):
        await repo.get_by_id_and_user(uuid.uuid4(), user_a.id)


@pytest.mark.asyncio
async def test_repository_active_by_booking(db_session: AsyncSession) -> None:
    """Verify get_active_by_booking returns active jobs and ignores terminal jobs."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Active Job User")
    db_session.add(user)
    await db_session.flush()

    repo = ScheduledJobRepository(db_session)
    booking_id = uuid.uuid4()

    # Create job in SCHEDULED state
    job = await repo.create_job(
        user_id=user.id,
        booking_id=booking_id,
        job_type=JobType.TATKAL_BOOKING,
        execute_at=datetime.now(UTC) + timedelta(hours=1),
    )

    active = await repo.get_active_by_booking(booking_id)
    assert active is not None
    assert active.id == job.id

    # Mark job as CANCELLED (terminal)
    await repo.update_status(job.id, JobStatus.CANCELLED)

    # Now no active job should be found
    active_after = await repo.get_active_by_booking(booking_id)
    assert active_after is None


@pytest.mark.asyncio
async def test_repository_due_jobs_and_next_due(db_session: AsyncSession) -> None:
    """Verify get_due_jobs and get_next_due_time ordering and filtering."""
    user = User(external_user_id=f"user_{uuid.uuid4()}", display_name="Due Job User")
    db_session.add(user)
    await db_session.flush()

    repo = ScheduledJobRepository(db_session)
    now = datetime.now(UTC)

    # Job 1: due 10 minutes ago
    job1 = await repo.create_job(
        user_id=user.id,
        booking_id=uuid.uuid4(),
        job_type=JobType.TATKAL_BOOKING,
        execute_at=now - timedelta(minutes=10),
    )
    # Job 2: due in 30 minutes
    job2 = await repo.create_job(
        user_id=user.id,
        booking_id=uuid.uuid4(),
        job_type=JobType.TATKAL_BOOKING,
        execute_at=now + timedelta(minutes=30),
    )

    # Fetch due jobs as of now
    due = await repo.get_due_jobs(due_before=now)
    due_ids = [j.id for j in due]
    assert job1.id in due_ids
    assert job2.id not in due_ids

    # Next due time should be approximately job2's execute_at (the earliest upcoming scheduled job in the future)
    next_due = await repo.get_next_due_time(now=now)
    assert next_due is not None
    assert next_due.timestamp() == pytest.approx((now + timedelta(minutes=30)).timestamp(), abs=5)
