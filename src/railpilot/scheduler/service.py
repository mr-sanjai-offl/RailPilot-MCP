"""High-level Tatkal scheduler service orchestrating scheduling, cancellation, and execution."""

import logging
import uuid
from typing import Any

from railpilot.booking.service import BookingService
from railpilot.config import Settings, get_settings
from railpilot.database.models.booking import Booking
from railpilot.database.models.scheduled_job import ScheduledJob
from railpilot.database.repositories.booking import BookingRepository
from railpilot.database.session import DatabaseManager, get_db_manager
from railpilot.exceptions import (
    BookingNotFoundError,
    ValidationError,
)
from railpilot.redis import RedisManager, get_redis_manager
from railpilot.scheduler.enums import JobStatus, JobType
from railpilot.scheduler.locks import TatkalDistributedLock
from railpilot.scheduler.repository import ScheduledJobRepository
from railpilot.scheduler.schemas import ScheduledJobRead
from railpilot.scheduler.state_machine import JobStateMachine
from railpilot.scheduler.timing import (
    Clock,
    SystemClock,
    calculate_tatkal_schedule,
)
from railpilot.schemas.enums import BookingWorkflowState, Quota

logger = logging.getLogger(__name__)

TATKAL_QUOTAS: frozenset[str] = frozenset({"TATKAL", "PREMIUM_TATKAL", "TQ", "PT"})


class TatkalSchedulerService:
    """Coordinates deterministic Tatkal booking scheduling with human-in-the-loop preparation."""

    def __init__(
        self,
        db_manager: DatabaseManager | None = None,
        redis_manager: RedisManager | None = None,
        booking_service: BookingService | None = None,
        settings: Settings | None = None,
        clock: Clock | None = None,
    ) -> None:
        self.db = db_manager or get_db_manager()
        self.redis = redis_manager or get_redis_manager()
        self.booking_service = booking_service
        self.settings = settings or get_settings()
        self.clock: Clock = clock or SystemClock()

    def _to_read_schema(self, job: ScheduledJob) -> ScheduledJobRead:
        return ScheduledJobRead(
            id=job.id,
            user_id=job.user_id,
            booking_id=job.booking_id,
            job_type=job.job_type,
            status=job.status,
            scheduled_for=job.execute_at,
            tatkal_class=job.tatkal_class,
            tatkal_quota=job.tatkal_quota,
            route_summary=job.route_summary,
            created_at=job.created_at,
            updated_at=job.updated_at,
            started_at=job.started_at,
            completed_at=job.completed_at,
            error_code=job.error_code,
            error_message=job.error_message,
        )

    async def schedule_tatkal_booking(
        self,
        booking_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Validate pre-conditions, calculate deterministic Tatkal opening, and persist schedule."""
        async with self.db.session() as session:
            booking_repo = BookingRepository(session)
            job_repo = ScheduledJobRepository(session)

            booking: Booking | None = await booking_repo.get_by_id_and_user(booking_id, user_id)
            if not booking:
                raise BookingNotFoundError(f"Booking {booking_id} not found for user {user_id}.")

            # 1. Pre-schedule validation
            missing: list[str] = []
            if not booking.source:
                missing.append("origin")
            if not booking.destination:
                missing.append("destination")
            if not booking.journey_date:
                missing.append("journey_date")
            if not booking.train_number:
                missing.append("train")
            if not booking.travel_class:
                missing.append("class")
            if not booking.passenger_ids:
                missing.append("passengers")

            if missing:
                logger.info(
                    "Cannot schedule incomplete booking %s. Missing: %s", booking_id, missing
                )
                return {
                    "status": "incomplete",
                    "booking_id": str(booking.id),
                    "missing": missing,
                }

            # Check quota is Tatkal
            quota_norm = booking.quota.upper().strip()
            if (
                quota_norm not in TATKAL_QUOTAS
                and quota_norm != Quota.TATKAL.value
                and quota_norm != Quota.PREMIUM_TATKAL.value
            ):
                raise ValidationError(
                    f"Booking quota must be TATKAL or PREMIUM_TATKAL to schedule a Tatkal job. Current quota is '{booking.quota}'.",
                    details={"booking_id": str(booking_id), "quota": booking.quota},
                )

            # Check workflow state is schedulable (not cancelled or completed)
            if booking.workflow_state in (
                BookingWorkflowState.COMPLETED,
                BookingWorkflowState.CANCELLED,
                BookingWorkflowState.FAILED,
            ):
                raise ValidationError(
                    f"Booking is in terminal state '{booking.workflow_state.value}' and cannot be scheduled.",
                    details={"booking_id": str(booking_id), "state": booking.workflow_state.value},
                )

            # 2. Check for existing active job to prevent duplicate scheduling
            existing_job = await job_repo.get_active_by_booking(booking.id)
            if existing_job:
                logger.info(
                    "Found existing active Tatkal job %s for booking %s. Returning existing job.",
                    existing_job.id,
                    booking.id,
                )
                return {
                    "status": "ok",
                    "data": {
                        "job_id": str(existing_job.id),
                        "booking_id": str(booking.id),
                        "status": existing_job.status.value,
                        "scheduled_for": existing_job.execute_at.isoformat(),
                        "class": existing_job.tatkal_class or booking.travel_class,
                        "quota": existing_job.tatkal_quota or booking.quota,
                        "route_summary": existing_job.route_summary
                        or f"{booking.source} -> {booking.destination}",
                        "is_duplicate": True,
                    },
                }

            # 3. Calculate deterministic Tatkal schedule
            schedule_info = calculate_tatkal_schedule(
                journey_date=booking.journey_date,
                travel_class=booking.travel_class,
                clock=self.clock,
            )

            # If opening time has already passed
            if (
                not schedule_info.can_schedule
                and schedule_info.reason == "TATKAL_WINDOW_ALREADY_OPEN"
            ):
                logger.info(
                    "Tatkal window already open for booking %s on %s",
                    booking.id,
                    booking.journey_date,
                )
                return {
                    "status": "already_open",
                    "code": "TATKAL_WINDOW_ALREADY_OPEN",
                    "message": "Tatkal window is already open. You can proceed directly to booking preparation.",
                    "booking_id": str(booking.id),
                    "scheduled_for": schedule_info.opening_datetime.isoformat(),
                    "class": booking.travel_class,
                }

            # 4. Persist new scheduled job
            route = f"{booking.source} -> {booking.destination} ({booking.train_number})"
            job = await job_repo.create_job(
                user_id=user_id,
                booking_id=booking.id,
                execute_at=schedule_info.opening_datetime_utc,
                tatkal_class=booking.travel_class,
                tatkal_quota=booking.quota,
                route_summary=route,
                job_type=JobType.TATKAL_BOOKING.value,
            )
            await session.commit()
            await session.refresh(job)

            logger.info(
                "Created Tatkal scheduled job %s for booking %s (Opening at %s)",
                job.id,
                booking.id,
                schedule_info.opening_datetime.isoformat(),
            )

            return {
                "status": "ok",
                "data": {
                    "job_id": str(job.id),
                    "booking_id": str(booking.id),
                    "status": job.status.value,
                    "scheduled_for": job.execute_at.isoformat(),
                    "class": job.tatkal_class,
                    "quota": job.tatkal_quota,
                    "route_summary": job.route_summary,
                    "is_duplicate": False,
                },
            }

    async def get_scheduled_job(
        self,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> ScheduledJobRead:
        """Fetch a specific scheduled job with strict user ownership validation."""
        async with self.db.session() as session:
            repo = ScheduledJobRepository(session)
            job = await repo.get_by_id_and_user(job_id, user_id)
            return self._to_read_schema(job)

    async def get_scheduled_jobs(
        self,
        user_id: uuid.UUID,
        status: str | None = None,
        limit: int = 50,
    ) -> list[ScheduledJobRead]:
        """Fetch active or filtered scheduled jobs strictly scoped to the requesting user."""
        async with self.db.session() as session:
            repo = ScheduledJobRepository(session)
            parsed_status = JobStatus.from_str(status) if status else None
            jobs = await repo.list_by_user(user_id=user_id, status=parsed_status, limit=limit)
            return [self._to_read_schema(j) for j in jobs]

    async def cancel_scheduled_job(
        self,
        job_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Cancel an active scheduled job verifying state cancellability and user ownership."""
        async with self.db.session() as session:
            repo = ScheduledJobRepository(session)
            job = await repo.get_by_id_and_user(job_id, user_id)

            if not JobStateMachine.is_cancellable(job.status):
                raise ValidationError(
                    f"Cannot cancel job in non-cancellable state '{job.status.value}'.",
                    details={"job_id": str(job_id), "status": job.status.value},
                )

            updated = await repo.update_status(job.id, JobStatus.CANCELLED)
            await session.commit()
            logger.info("Cancelled scheduled job %s for user %s", job_id, user_id)

            return {
                "status": "ok",
                "data": {
                    "job_id": str(updated.id),
                    "status": updated.status.value,
                    "cancelled": True,
                },
            }

    async def execute_job(self, job_id: uuid.UUID) -> bool:
        """Execute a due Tatkal job with distributed locking and human-in-the-loop preparation."""
        lock = TatkalDistributedLock(
            redis_manager=self.redis,
            job_id=job_id,
            ttl_seconds=self.settings.SCHEDULER_LOCK_TTL_SECONDS,
        )

        # 1. Acquire distributed lock to prevent duplicate worker execution
        acquired = await lock.acquire()
        if not acquired:
            logger.warning(
                "Could not acquire distributed lock for Tatkal job %s. Skipping.", job_id
            )
            return False

        try:
            async with self.db.session() as session:
                repo = ScheduledJobRepository(session)
                job = await repo.get_by_id(job_id)
                if not job:
                    logger.error("Job %s disappeared before execution.", job_id)
                    return False

                # Ensure job is still in SCHEDULED state
                if job.status != JobStatus.SCHEDULED:
                    logger.warning(
                        "Job %s is in state '%s', not SCHEDULED. Skipping.",
                        job_id,
                        job.status.value,
                    )
                    return False

                # Transition SCHEDULED -> PREPARING
                await repo.update_status(job.id, JobStatus.PREPARING)
                await session.commit()
                logger.info("Job %s transitioned to PREPARING.", job.id)

            # 2. Reload booking state and run preparation
            async with self.db.session() as session:
                repo = ScheduledJobRepository(session)
                booking_repo = BookingRepository(session)

                job = await repo.get_by_id(job_id)
                if not job or not job.booking_id:
                    logger.error("Job %s has no booking reference.", job_id)
                    return False

                booking = await booking_repo.get_by_id_and_user(job.booking_id, job.user_id)
                if not booking:
                    await repo.update_status(
                        job.id,
                        JobStatus.FAILED,
                        error_code="BOOKING_NOT_FOUND",
                        error_message="Associated booking record was not found.",
                    )
                    await session.commit()
                    return False

                # Execute preparation via BookingService
                if self.booking_service:
                    prep_res = await self.booking_service.prepare_booking(
                        booking.id, booking.user_id
                    )
                    if prep_res.get("status") == "incomplete":
                        await repo.update_status(
                            job.id,
                            JobStatus.FAILED,
                            error_code="BOOKING_INCOMPLETE",
                            error_message=f"Missing fields: {prep_res.get('missing')}",
                        )
                        await session.commit()
                        return False

                # 3. Transition PREPARING -> READY_FOR_HANDOFF -> USER_ACTION_REQUIRED
                await repo.update_status(job.id, JobStatus.READY_FOR_HANDOFF)
                await repo.update_status(job.id, JobStatus.USER_ACTION_REQUIRED)
                await session.commit()

                logger.info(
                    "Job %s successfully prepared and advanced to USER_ACTION_REQUIRED for human handoff.",
                    job.id,
                )
                return True

        except Exception as exc:  # noqa: BLE001
            logger.error("Unhandled error executing Tatkal job %s: %s", job_id, exc, exc_info=True)
            try:
                async with self.db.session() as err_session:
                    err_repo = ScheduledJobRepository(err_session)
                    await err_repo.update_status(
                        job_id,
                        JobStatus.FAILED,
                        error_code="EXECUTION_ERROR",
                        error_message=str(exc)[:500],
                    )
                    await err_session.commit()
            except Exception as inner_exc:  # noqa: BLE001
                logger.error("Failed to record failure for job %s: %s", job_id, inner_exc)
            return False

        finally:
            await lock.release()
