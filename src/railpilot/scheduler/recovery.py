"""Startup and restart recovery manager for missed or stale scheduled jobs."""

import logging
from datetime import UTC
from typing import TYPE_CHECKING

from sqlalchemy import select

from railpilot.database.session import DatabaseManager
from railpilot.scheduler.enums import JobStatus
from railpilot.scheduler.repository import ScheduledJobRepository
from railpilot.scheduler.timing import Clock, SystemClock

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


class RecoveryManager:
    """Detects and reconciles scheduled jobs that were missed due to downtime or restart."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        clock: Clock | None = None,
    ) -> None:
        self.db = db_manager
        self.clock: Clock = clock or SystemClock()

    async def recover_missed_jobs(self) -> dict[str, int]:
        """Scan for due or overdue SCHEDULED jobs and reconcile them safely."""
        now_utc = self.clock.now(UTC)
        current_date = self.clock.now().date()
        stats = {"recovered": 0, "expired": 0, "failed": 0}

        async with self.db.session() as session:
            from railpilot.database.models.booking import Booking
            from railpilot.database.models.scheduled_job import ScheduledJob

            stmt = (
                select(ScheduledJob)
                .where(
                    ScheduledJob.status == JobStatus.SCHEDULED,
                    ScheduledJob.execute_at <= now_utc,
                )
                .order_by(ScheduledJob.execute_at.asc())
            )
            result = await session.execute(stmt)
            overdue_jobs = list(result.scalars().all())

            if not overdue_jobs:
                logger.info("Scheduler recovery check: 0 overdue jobs found.")
                return stats

            logger.info(
                "Scheduler recovery check: %d overdue jobs found. Reconciling...", len(overdue_jobs)
            )
            repo = ScheduledJobRepository(session)

            for job in overdue_jobs:
                try:
                    # Check if associated booking is still valid
                    booking: Booking | None = None
                    if job.booking_id:
                        b_stmt = select(Booking).where(Booking.id == job.booking_id)
                        b_res = await session.execute(b_stmt)
                        booking = b_res.scalars().first()

                    # If journey date is already in the past, job is unrecoverable -> EXPIRED
                    if booking and booking.journey_date < current_date:
                        await repo.update_status(
                            job.id,
                            JobStatus.EXPIRED,
                            error_code="JOURNEY_DATE_PASSED",
                            error_message=(
                                f"Tatkal opening passed during downtime and journey date {booking.journey_date} "
                                f"is now in the past."
                            ),
                        )
                        stats["expired"] += 1
                        logger.info(
                            "Marked missed job %s as EXPIRED (journey date in past).", job.id
                        )
                    else:
                        # Window opened during downtime but booking is still actionable for today/future
                        # Transition SCHEDULED -> PREPARING -> READY_FOR_HANDOFF -> USER_ACTION_REQUIRED
                        await repo.update_status(job.id, JobStatus.PREPARING)
                        await repo.update_status(job.id, JobStatus.READY_FOR_HANDOFF)
                        await repo.update_status(job.id, JobStatus.USER_ACTION_REQUIRED)
                        stats["recovered"] += 1
                        logger.info(
                            "Recovered missed job %s: advanced to USER_ACTION_REQUIRED for human handoff.",
                            job.id,
                        )

                except Exception as exc:  # noqa: BLE001
                    logger.error(
                        "Failed to reconcile overdue job %s: %s", job.id, exc, exc_info=True
                    )
                    stats["failed"] += 1

            await session.commit()

        logger.info("Scheduler recovery complete: %s", stats)
        return stats
