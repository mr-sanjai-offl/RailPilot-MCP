"""Database repository for scheduled job persistence, transitions, and user isolation."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.database.models.scheduled_job import ScheduledJob
from railpilot.exceptions import JobNotFoundError, UnauthorizedResourceError
from railpilot.scheduler.enums import JobStatus, JobType
from railpilot.scheduler.state_machine import TERMINAL_STATES, JobStateMachine


class ScheduledJobRepository:
    """Encapsulates database operations for scheduled jobs with strict ownership enforcement."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_job(
        self,
        user_id: uuid.UUID,
        booking_id: uuid.UUID,
        execute_at: datetime,
        tatkal_class: str = "3A",
        tatkal_quota: str = "TATKAL",
        route_summary: str = "Route",
        job_type: str = JobType.TATKAL_BOOKING.value,
    ) -> ScheduledJob:
        """Create and persist a new scheduled job record."""
        job = ScheduledJob(
            user_id=user_id,
            booking_id=booking_id,
            job_type=job_type,
            execute_at=execute_at,
            status=JobStatus.SCHEDULED,
            tatkal_class=tatkal_class,
            tatkal_quota=tatkal_quota,
            route_summary=route_summary,
        )
        self.session.add(job)
        await self.session.flush()
        return job

    async def get_by_id_and_user(
        self,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> ScheduledJob:
        """Retrieve job verifying explicit user ownership."""
        stmt = select(ScheduledJob).where(ScheduledJob.id == job_id)
        result = await self.session.execute(stmt)
        job = result.scalars().first()

        if not job:
            raise JobNotFoundError(f"Scheduled job {job_id} not found.")

        if job.user_id != user_id:
            raise UnauthorizedResourceError(
                f"Scheduled job {job_id} does not belong to user {user_id}."
            )

        return job

    async def get_by_id(self, job_id: uuid.UUID) -> ScheduledJob | None:
        """Internal retrieval by ID without user ownership check (used by background worker)."""
        stmt = select(ScheduledJob).where(ScheduledJob.id == job_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_active_by_booking(
        self,
        booking_id: uuid.UUID,
    ) -> ScheduledJob | None:
        """Find any non-terminal scheduled job already associated with a booking."""
        terminal_values = list(TERMINAL_STATES) + [s.value for s in TERMINAL_STATES]
        stmt = (
            select(ScheduledJob)
            .where(
                ScheduledJob.booking_id == booking_id,
                ScheduledJob.status.notin_(terminal_values),
            )
            .order_by(ScheduledJob.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def list_by_user(
        self,
        user_id: uuid.UUID,
        status: JobStatus | None = None,
        limit: int = 50,
    ) -> Sequence[ScheduledJob]:
        """List scheduled jobs owned by the user, ordered by opening time ascending."""
        conditions = [ScheduledJob.user_id == user_id]
        if status:
            conditions.append(ScheduledJob.status == status)

        stmt = (
            select(ScheduledJob)
            .where(*conditions)
            .order_by(ScheduledJob.execute_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_status(
        self,
        job_id: uuid.UUID,
        target_status: JobStatus,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> ScheduledJob:
        """Transition job to a new lifecycle state with state machine validation."""
        stmt = select(ScheduledJob).where(ScheduledJob.id == job_id)
        result = await self.session.execute(stmt)
        job = result.scalars().first()

        if not job:
            raise JobNotFoundError(f"Scheduled job {job_id} not found.")

        # Enforce deterministic transition rules
        JobStateMachine.validate_transition(job.status, target_status)

        job.status = target_status
        now = datetime.now(UTC)
        job.updated_at = now

        if started_at is not None:
            job.started_at = started_at
        elif target_status == JobStatus.PREPARING and job.started_at is None:
            job.started_at = now

        if completed_at is not None:
            job.completed_at = completed_at
        elif JobStateMachine.is_terminal(target_status) and job.completed_at is None:
            job.completed_at = now

        if error_code is not None:
            job.error_code = error_code
        if error_message is not None:
            job.error_message = error_message

        await self.session.flush()
        return job

    async def get_due_jobs(
        self,
        now: datetime | None = None,
        limit: int = 20,
        due_before: datetime | None = None,
    ) -> Sequence[ScheduledJob]:
        """Fetch SCHEDULED jobs whose execute_at is on or before cutoff."""
        cutoff = due_before or now or datetime.now(UTC)
        stmt = (
            select(ScheduledJob)
            .where(
                ScheduledJob.status == JobStatus.SCHEDULED,
                ScheduledJob.execute_at <= cutoff,
            )
            .order_by(ScheduledJob.execute_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_next_due_time(
        self,
        now: datetime | None = None,
    ) -> datetime | None:
        """Find the earliest execute_at of pending SCHEDULED jobs in the future."""
        cutoff = now or datetime.now(UTC)
        stmt = (
            select(ScheduledJob.execute_at)
            .where(
                ScheduledJob.status == JobStatus.SCHEDULED,
                ScheduledJob.execute_at > cutoff,
            )
            .order_by(ScheduledJob.execute_at.asc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()
