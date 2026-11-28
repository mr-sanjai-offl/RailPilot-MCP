"""Background worker process executing due Tatkal jobs with efficient sleep and wake events."""

import asyncio
import logging
from contextlib import suppress
from datetime import UTC
from typing import Any

from railpilot.database.session import DatabaseManager
from railpilot.scheduler.recovery import RecoveryManager
from railpilot.scheduler.repository import ScheduledJobRepository
from railpilot.scheduler.service import TatkalSchedulerService
from railpilot.scheduler.timing import Clock, SystemClock

logger = logging.getLogger(__name__)


class TatkalSchedulerWorker:
    """Asynchronous background worker that executes Tatkal jobs at exact opening instants."""

    def __init__(
        self,
        scheduler_service: TatkalSchedulerService,
        db_manager: DatabaseManager,
        clock: Clock | None = None,
        poll_interval_seconds: int = 30,
    ) -> None:
        self.service = scheduler_service
        self.db = db_manager
        self.clock: Clock = clock or SystemClock()
        self.poll_interval = poll_interval_seconds
        self._shutdown_event = asyncio.Event()
        self._wake_event = asyncio.Event()
        self._task: asyncio.Task[None] | None = None

    def trigger_wake(self) -> None:
        """Wake the scheduler loop immediately when a new job is scheduled."""
        self._wake_event.set()

    async def start(self) -> None:
        """Start the background scheduler task and perform restart recovery."""
        if self._task and not self._task.done():
            return

        logger.info("Starting Tatkal Scheduler background worker...")
        # 1. Reconcile any jobs missed while application was down
        recovery = RecoveryManager(self.db, clock=self.clock)
        await recovery.recover_missed_jobs()

        self._shutdown_event.clear()
        self._wake_event.clear()
        self._task = asyncio.create_task(self._run_loop(), name="tatkal_scheduler_worker")

    async def stop(self) -> None:
        """Signal the worker to terminate and wait for current cycle to complete."""
        if not self._task or self._task.done():
            return

        logger.info("Stopping Tatkal Scheduler background worker...")
        self._shutdown_event.set()
        self._wake_event.set()  # Break out of any sleep immediately

        try:
            await asyncio.wait_for(self._task, timeout=5.0)
        except (TimeoutError, asyncio.CancelledError):
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task

        logger.info("Tatkal Scheduler background worker stopped.")

    async def _run_loop(self) -> None:
        """Main execution loop computing dynamic wait intervals based on next due job."""
        while not self._shutdown_event.is_set():
            try:
                # 1. Process all currently due jobs
                now_utc = self.clock.now(UTC)
                due_jobs: list[Any] = []

                async with self.db.session() as session:
                    repo = ScheduledJobRepository(session)
                    due_records = await repo.get_due_jobs(now=now_utc, limit=20)
                    due_jobs = list(due_records)

                for job in due_jobs:
                    if self._shutdown_event.is_set():
                        break
                    logger.info(
                        "Executing due Tatkal job %s (scheduled for %s)", job.id, job.execute_at
                    )
                    await self.service.execute_job(job.id)

                # 2. Determine sleep duration to the next due job
                async with self.db.session() as session:
                    repo = ScheduledJobRepository(session)
                    next_due = await repo.get_next_due_time(now=now_utc)

                wait_seconds: float = float(self.poll_interval)
                if next_due:
                    diff = (next_due - now_utc).total_seconds()
                    # Sleep until the next job is due, bounded by poll_interval
                    wait_seconds = max(0.5, min(diff, float(self.poll_interval)))

                # 3. Efficient wait: sleep until wait_seconds elapse or wake_event triggers
                self._wake_event.clear()
                try:
                    await asyncio.wait_for(self._wake_event.wait(), timeout=wait_seconds)
                except TimeoutError:
                    pass  # Normal timeout when time elapses

            except asyncio.CancelledError:
                break
            except Exception as exc:  # noqa: BLE001
                logger.error("Error in Tatkal Scheduler worker loop: %s", exc, exc_info=True)
                await asyncio.sleep(2.0)
