"""Browser session handoff service orchestrating secure human-in-the-loop preparation."""

import json
import logging
import uuid
from datetime import UTC, timedelta
from typing import Any

from railpilot.browser.enums import BrowserHandoffResult, BrowserSessionStatus
from railpilot.browser.handoff import create_browser_handoff_context
from railpilot.browser.providers import BrowserProvider, HumanBrowserProvider, MockBrowserProvider
from railpilot.browser.repository import BrowserSessionRepository
from railpilot.browser.schemas import BrowserSessionRead
from railpilot.browser.security import generate_handoff_token, hash_handoff_token
from railpilot.browser.session import BrowserSessionStateMachine
from railpilot.config import Settings, get_settings
from railpilot.database.models.booking import Booking
from railpilot.database.models.browser_session import BrowserSession
from railpilot.database.models.scheduled_job import ScheduledJob
from railpilot.database.repositories.booking import BookingRepository
from railpilot.database.session import DatabaseManager, get_db_manager
from railpilot.exceptions import (
    BookingNotFoundError,
    BookingNotHandoffReadyError,
    BrowserSessionClosedError,
    BrowserSessionExpiredError,
    InvalidBrowserSessionTransitionError,
    ValidationError,
)
from railpilot.redis import RedisManager, get_redis_manager
from railpilot.scheduler.enums import JobStatus
from railpilot.scheduler.timing import Clock, SystemClock
from railpilot.schemas.enums import BookingWorkflowState

logger = logging.getLogger(__name__)

ELIGIBLE_BOOKING_STATES: frozenset[BookingWorkflowState] = frozenset(
    {
        BookingWorkflowState.REVIEW,
        BookingWorkflowState.USER_CONFIRMED,
        BookingWorkflowState.BOOKING_HANDOFF,
    }
)


class BrowserHandoffService:
    """Orchestrates secure browser handoff generation, validation, and human-in-the-loop tracking."""

    def __init__(
        self,
        db_manager: DatabaseManager | None = None,
        redis_manager: RedisManager | None = None,
        provider: BrowserProvider | None = None,
        settings: Settings | None = None,
        clock: Clock | None = None,
    ) -> None:
        self.db = db_manager or get_db_manager()
        self.redis = redis_manager or get_redis_manager()
        self.settings = settings or get_settings()
        self.clock: Clock = clock or SystemClock()

        if provider is not None:
            self.provider = provider
        elif self.settings.BROWSER_PROVIDER == "mock":
            self.provider = MockBrowserProvider()
        else:
            self.provider = HumanBrowserProvider()

    def _to_read_schema(self, session: BrowserSession) -> BrowserSessionRead:
        """Convert a database model to sanitized read schema."""
        return BrowserSessionRead(
            id=session.id,
            user_id=session.user_id,
            booking_id=session.booking_id,
            scheduled_job_id=session.scheduled_job_id,
            provider=session.provider,
            status=session.status,
            handoff_expires_at=session.handoff_expires_at,
            created_at=session.created_at,
            updated_at=session.updated_at,
            opened_at=session.opened_at,
            completed_at=session.completed_at,
            closed_at=session.closed_at,
            last_activity_at=session.last_activity_at,
            failure_code=session.failure_code,
            failure_message=session.failure_message,
            metadata_json=session.metadata_json,
        )

    async def create_browser_handoff(
        self,
        booking_id: uuid.UUID,
        user_id: uuid.UUID,
        scheduled_job_id: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Validate booking, generate a short-lived handoff token, and register session."""
        now_utc = self.clock.now(UTC)

        async with self.db.session() as session:
            booking_repo = BookingRepository(session)
            session_repo = BrowserSessionRepository(session)

            # 1. Ownership & existence validation
            booking: Booking | None = await booking_repo.get_by_id_and_user(booking_id, user_id)
            if not booking:
                raise BookingNotFoundError(f"Booking {booking_id} not found for user {user_id}.")

            # 2. Check for existing active, unexpired session (Idempotency)
            active_session = await session_repo.get_active_by_booking(booking_id)
            if active_session:
                exp = active_session.handoff_expires_at
                if exp.tzinfo is None:
                    exp = exp.replace(tzinfo=UTC)
                now_cmp = now_utc if now_utc.tzinfo is not None else now_utc.replace(tzinfo=UTC)
                if exp > now_cmp:
                    logger.info(
                        "Found active unexpired browser session %s for booking %s. Returning existing session.",
                        active_session.id,
                        booking_id,
                    )
                    return {
                        "status": "ok",
                        "data": {
                            "session_id": str(active_session.id),
                            "booking_id": str(booking.id),
                            "status": active_session.status.value,
                            "expires_at": active_session.handoff_expires_at.isoformat(),
                            "is_existing": True,
                        },
                    }
                # If existing session expired, mark it expired
                await session_repo.update_status(active_session.id, BrowserSessionStatus.EXPIRED)
                await session.commit()

            # 3. Validate Tatkal job state if scheduled_job_id provided
            if scheduled_job_id:
                job = await session.get(ScheduledJob, scheduled_job_id)
                if not job:
                    raise ValidationError(f"Scheduled job {scheduled_job_id} not found.")
                if job.user_id != user_id:
                    raise ValidationError(
                        f"Scheduled job {scheduled_job_id} does not belong to user {user_id}."
                    )
                if job.status not in (JobStatus.USER_ACTION_REQUIRED, JobStatus.READY_FOR_HANDOFF):
                    raise BookingNotHandoffReadyError(
                        f"Scheduled job {scheduled_job_id} is in state '{job.status.value}'. "
                        f"Tatkal handoff requires 'USER_ACTION_REQUIRED'.",
                        details={"job_id": str(scheduled_job_id), "status": job.status.value},
                    )
            else:
                # 4. Standard booking workflow validation
                if booking.workflow_state not in ELIGIBLE_BOOKING_STATES:
                    valid_states = sorted([s.value for s in ELIGIBLE_BOOKING_STATES])
                    raise BookingNotHandoffReadyError(
                        f"Booking {booking_id} is in state '{booking.workflow_state.value}'. "
                        f"Browser handoff requires one of: {valid_states}.",
                        details={
                            "booking_id": str(booking_id),
                            "current_state": booking.workflow_state.value,
                            "eligible_states": valid_states,
                        },
                    )

            # 5. Check completeness of booking details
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
                return {
                    "status": "incomplete",
                    "booking_id": str(booking.id),
                    "missing": missing,
                }

            # 6. Generate cryptographic token and hash
            raw_token = generate_handoff_token()
            token_hash = hash_handoff_token(raw_token)
            expires_at = now_utc + timedelta(seconds=self.settings.BROWSER_HANDOFF_TTL_SECONDS)

            # 7. Build sanitized context
            handoff_context = create_browser_handoff_context(booking)

            # 8. Create session record
            provider_name = "mock" if isinstance(self.provider, MockBrowserProvider) else "human"
            created_session = await session_repo.create_session(
                user_id=user_id,
                booking_id=booking.id,
                scheduled_job_id=scheduled_job_id,
                provider=provider_name,
                handoff_token_hash=token_hash,
                handoff_expires_at=expires_at,
                metadata_json={"context": handoff_context},
                initial_status=BrowserSessionStatus.READY,
            )

            # Transition booking workflow state to BOOKING_HANDOFF if not already there
            if booking.workflow_state in (
                BookingWorkflowState.REVIEW,
                BookingWorkflowState.USER_CONFIRMED,
            ):
                booking.workflow_state = BookingWorkflowState.BOOKING_HANDOFF

            await session.commit()
            await session.refresh(created_session)
            session_id = created_session.id

        # 9. Notify provider
        await self.provider.create_session(session_id, handoff_context)

        # 10. Optional Redis cache metadata (non-fatal on failure)
        if self.redis:
            try:
                redis_key = f"railpilot:browser:session:{session_id}"
                await self.redis.set(
                    redis_key,
                    json.dumps(
                        {
                            "session_id": str(session_id),
                            "booking_id": str(booking_id),
                            "status": BrowserSessionStatus.READY.value,
                            "expires_at": expires_at.isoformat(),
                        }
                    ),
                    ex=self.settings.BROWSER_HANDOFF_TTL_SECONDS,
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to cache browser session in Redis: %s", exc)

        logger.info(
            "Created browser handoff session %s for user %s, booking %s (Expires: %s)",
            session_id,
            user_id,
            booking_id,
            expires_at.isoformat(),
        )

        return {
            "status": "ok",
            "data": {
                "session_id": str(session_id),
                "booking_id": str(booking_id),
                "status": BrowserSessionStatus.READY.value,
                "expires_at": expires_at.isoformat(),
                "handoff": {
                    "type": "browser_session",
                    "token": raw_token,
                    "expires_at": expires_at.isoformat(),
                },
            },
        }

    async def get_browser_session(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Fetch current browser session status with user isolation and expiration check."""
        now_utc = self.clock.now(UTC)

        async with self.db.session() as session:
            repo = BrowserSessionRepository(session)
            browser_session = await repo.get_by_id_and_user(session_id, user_id)

            # Check expiration
            exp = browser_session.handoff_expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=UTC)
            now_cmp = now_utc if now_utc.tzinfo is not None else now_utc.replace(tzinfo=UTC)

            if (
                browser_session.status
                not in (BrowserSessionStatus.CLOSED, BrowserSessionStatus.EXPIRED)
                and exp <= now_cmp
            ):
                browser_session = await repo.update_status(
                    browser_session.id, BrowserSessionStatus.EXPIRED
                )
                await session.commit()

            status = browser_session.status
            required_action = (
                "OPEN_BROWSER_SESSION" if status == BrowserSessionStatus.READY else None
            )

            return {
                "status": "ok",
                "data": {
                    "session_id": str(browser_session.id),
                    "status": status.value,
                    "expires_at": browser_session.handoff_expires_at.isoformat(),
                    "booking_id": str(browser_session.booking_id),
                    "required_action": required_action,
                },
            }

    async def list_browser_sessions(
        self,
        user_id: uuid.UUID,
        status: str | None = None,
        booking_id: uuid.UUID | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """List browser sessions strictly scoped to user."""
        async with self.db.session() as session:
            repo = BrowserSessionRepository(session)
            parsed_status = BrowserSessionStatus.from_str(status) if status else None
            sessions = await repo.list_by_user(
                user_id=user_id, status=parsed_status, booking_id=booking_id, limit=limit
            )
            return {
                "status": "ok",
                "sessions": [
                    {
                        "session_id": str(s.id),
                        "booking_id": str(s.booking_id),
                        "status": s.status.value,
                        "provider": s.provider,
                        "expires_at": s.handoff_expires_at.isoformat(),
                        "created_at": s.created_at.isoformat(),
                    }
                    for s in sessions
                ],
                "count": len(sessions),
            }

    async def close_browser_session(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """Close an active browser session with user ownership validation."""
        async with self.db.session() as session:
            repo = BrowserSessionRepository(session)
            browser_session = await repo.get_by_id_and_user(session_id, user_id)

            if not BrowserSessionStateMachine.is_closable(browser_session.status):
                raise InvalidBrowserSessionTransitionError(
                    f"Browser session {session_id} cannot be closed from state '{browser_session.status.value}'.",
                    details={"session_id": str(session_id), "status": browser_session.status.value},
                )

            await repo.update_status(
                browser_session.id,
                BrowserSessionStatus.CLOSED,
                cancellation_reason=reason,
            )
            await session.commit()

        # Notify provider
        await self.provider.close_session(session_id)

        # Invalidate Redis key if present
        if self.redis:
            try:
                await self.redis.delete(f"railpilot:browser:session:{session_id}")
            except Exception as exc:  # noqa: BLE001
                logger.warning("Failed to delete Redis session key on close: %s", exc)

        logger.info("Closed browser session %s for user %s", session_id, user_id)
        return {
            "status": "ok",
            "data": {
                "session_id": str(session_id),
                "status": BrowserSessionStatus.CLOSED.value,
                "closed": True,
            },
        }

    async def complete_browser_handoff(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        result: str = "BOOKING_SUBMITTED",
    ) -> dict[str, Any]:
        """Record user-controlled completion signal without autonomous transaction execution."""
        now_utc = self.clock.now(UTC)
        parsed_result = BrowserHandoffResult.from_str(result)

        async with self.db.session() as session:
            repo = BrowserSessionRepository(session)
            booking_repo = BookingRepository(session)

            browser_session = await repo.get_by_id_and_user(session_id, user_id)

            # Check expiration
            exp = browser_session.handoff_expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=UTC)
            now_cmp = now_utc if now_utc.tzinfo is not None else now_utc.replace(tzinfo=UTC)

            if exp <= now_cmp:
                await repo.update_status(browser_session.id, BrowserSessionStatus.EXPIRED)
                await session.commit()
                raise BrowserSessionExpiredError(
                    f"Browser session {session_id} has expired and cannot be completed.",
                    details={"session_id": str(session_id)},
                )

            if browser_session.status == BrowserSessionStatus.CLOSED:
                raise BrowserSessionClosedError(
                    f"Browser session {session_id} is closed and cannot be completed.",
                    details={"session_id": str(session_id)},
                )

            # Determine target state based on result
            target_status = (
                BrowserSessionStatus.COMPLETED
                if parsed_result == BrowserHandoffResult.BOOKING_SUBMITTED
                else BrowserSessionStatus.FAILED
            )

            # Ensure valid state progression if completing from earlier states
            if target_status == BrowserSessionStatus.COMPLETED and browser_session.status in (
                BrowserSessionStatus.READY,
                BrowserSessionStatus.USER_OPENED,
            ):
                browser_session = await repo.update_status(
                    browser_session.id, BrowserSessionStatus.USER_ACTION_REQUIRED
                )

            updated_session = await repo.update_status(
                browser_session.id,
                target_status,
                failure_code=None
                if target_status == BrowserSessionStatus.COMPLETED
                else parsed_result.value,
                failure_message=None
                if target_status == BrowserSessionStatus.COMPLETED
                else f"Handoff ended with result: {parsed_result.value}",
            )

            # If user submitted booking, advance associated booking state
            booking = await booking_repo.get_by_id_and_user(browser_session.booking_id, user_id)
            if booking:
                if target_status == BrowserSessionStatus.COMPLETED:
                    booking.workflow_state = BookingWorkflowState.COMPLETED
                elif parsed_result == BrowserHandoffResult.USER_CANCELLED:
                    booking.workflow_state = BookingWorkflowState.CANCELLED

            await session.commit()

        logger.info(
            "Browser session %s completed by user %s with result: %s",
            session_id,
            user_id,
            parsed_result.value,
        )

        return {
            "status": "ok",
            "data": {
                "session_id": str(session_id),
                "status": updated_session.status.value,
                "result": parsed_result.value,
                "completed": True,
            },
        }

    async def expire_stale_sessions(self) -> int:
        """Background sweep expiring sessions that passed their handoff_expires_at."""
        now_utc = self.clock.now(UTC)
        count = 0

        async with self.db.session() as session:
            repo = BrowserSessionRepository(session)
            stale_sessions = await repo.get_expired_sessions(cutoff=now_utc)

            for s in stale_sessions:
                try:
                    await repo.update_status(s.id, BrowserSessionStatus.EXPIRED)
                    count += 1
                except Exception as exc:  # noqa: BLE001
                    logger.error("Failed to expire stale session %s: %s", s.id, exc)

            if count > 0:
                await session.commit()
                logger.info("Expired %d stale browser handoff sessions", count)

        return count
