"""Repository encapsulating database operations for browser handoff sessions."""

import logging
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from railpilot.browser.enums import BrowserSessionStatus
from railpilot.browser.session import TERMINAL_SESSION_STATES, BrowserSessionStateMachine
from railpilot.database.models.browser_session import BrowserSession
from railpilot.exceptions import (
    BrowserSessionNotFoundError,
    UnauthorizedResourceError,
)

logger = logging.getLogger(__name__)


class BrowserSessionRepository:
    """Manages database access and persistence for browser handoff sessions with strict ownership."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_session(
        self,
        user_id: uuid.UUID,
        booking_id: uuid.UUID,
        handoff_token_hash: str,
        handoff_expires_at: datetime | None = None,
        scheduled_job_id: uuid.UUID | None = None,
        provider: str = "mock",
        metadata_json: dict[str, Any] | None = None,
        initial_status: BrowserSessionStatus = BrowserSessionStatus.READY,
        expires_at: datetime | None = None,
        session_context: dict[str, Any] | None = None,
    ) -> BrowserSession:
        """Create and persist a new browser handoff session record."""
        exp = handoff_expires_at or expires_at
        if exp is None:
            raise ValueError("Either handoff_expires_at or expires_at must be provided.")
        meta = metadata_json or session_context

        browser_session = BrowserSession(
            user_id=user_id,
            booking_id=booking_id,
            scheduled_job_id=scheduled_job_id,
            provider=provider,
            status=initial_status,
            handoff_token_hash=handoff_token_hash,
            handoff_expires_at=exp,
            metadata_json=meta,
        )
        self.session.add(browser_session)
        await self.session.flush()
        return browser_session

    async def get_by_id_and_user(
        self,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> BrowserSession:
        """Retrieve a session strictly validating user ownership."""
        stmt = select(BrowserSession).where(BrowserSession.id == session_id)
        result = await self.session.execute(stmt)
        record = result.scalars().first()

        if not record:
            raise BrowserSessionNotFoundError(f"Browser session {session_id} not found.")

        if record.user_id != user_id:
            logger.warning(
                "Access denied: user %s attempted to access browser session %s owned by %s",
                user_id,
                session_id,
                record.user_id,
            )
            raise UnauthorizedResourceError(
                f"Browser session {session_id} does not belong to user {user_id}.",
                details={"session_id": str(session_id), "user_id": str(user_id)},
            )

        return record

    async def get_by_id(self, session_id: uuid.UUID) -> BrowserSession | None:
        """Fetch a browser session by its primary ID without ownership check."""
        stmt = select(BrowserSession).where(BrowserSession.id == session_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_active_by_booking(
        self,
        booking_id: uuid.UUID,
    ) -> BrowserSession | None:
        """Find any non-terminal active browser session for a given booking."""
        terminal_values = list(TERMINAL_SESSION_STATES) + [s.value for s in TERMINAL_SESSION_STATES]
        stmt = (
            select(BrowserSession)
            .where(
                BrowserSession.booking_id == booking_id,
                BrowserSession.status.notin_(terminal_values),
            )
            .order_by(BrowserSession.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def list_by_user(
        self,
        user_id: uuid.UUID,
        status: BrowserSessionStatus | None = None,
        booking_id: uuid.UUID | None = None,
        limit: int = 50,
    ) -> Sequence[BrowserSession]:
        """List browser sessions owned by user with optional status and booking filters."""
        conditions = [BrowserSession.user_id == user_id]
        if status:
            conditions.append(BrowserSession.status == status)
        if booking_id:
            conditions.append(BrowserSession.booking_id == booking_id)

        stmt = (
            select(BrowserSession)
            .where(*conditions)
            .order_by(BrowserSession.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_status(
        self,
        session_id: uuid.UUID | BrowserSession,
        target_status: BrowserSessionStatus,
        opened_at: datetime | None = None,
        completed_at: datetime | None = None,
        closed_at: datetime | None = None,
        failure_code: str | None = None,
        failure_message: str | None = None,
        failure_reason: str | None = None,
        cancellation_reason: str | None = None,
    ) -> BrowserSession:
        """Advance browser session to a new state with strict state machine validation."""
        sid = session_id.id if isinstance(session_id, BrowserSession) else session_id
        stmt = select(BrowserSession).where(BrowserSession.id == sid)
        result = await self.session.execute(stmt)
        record = result.scalars().first()

        if not record:
            raise BrowserSessionNotFoundError(f"Browser session {sid} not found.")

        # Enforce state machine rules
        BrowserSessionStateMachine.validate_transition(record.status, target_status)

        now = datetime.now(UTC)
        record.status = target_status
        record.updated_at = now
        record.last_activity_at = now

        msg = failure_message or failure_reason or cancellation_reason
        if msg is not None:
            record.failure_message = msg

        if failure_code is not None:
            record.failure_code = failure_code

        if opened_at is not None:
            record.opened_at = opened_at
        elif target_status == BrowserSessionStatus.USER_OPENED and record.opened_at is None:
            record.opened_at = now

        if completed_at is not None:
            record.completed_at = completed_at
        elif target_status == BrowserSessionStatus.COMPLETED and record.completed_at is None:
            record.completed_at = now

        if closed_at is not None:
            record.closed_at = closed_at
        elif (
            target_status in (BrowserSessionStatus.CLOSED, BrowserSessionStatus.EXPIRED)
            and record.closed_at is None
        ):
            record.closed_at = now

        if failure_code is not None:
            record.failure_code = failure_code
        if failure_message is not None:
            record.failure_message = failure_message

        await self.session.flush()
        return record

    async def get_expired_sessions(
        self,
        cutoff: datetime | None = None,
        limit: int = 50,
    ) -> Sequence[BrowserSession]:
        """Fetch active browser sessions whose handoff_expires_at is at or before cutoff."""
        effective_cutoff = cutoff or datetime.now(UTC)
        active_statuses = [
            BrowserSessionStatus.CREATED,
            BrowserSessionStatus.READY,
            BrowserSessionStatus.USER_OPENED,
            BrowserSessionStatus.USER_ACTION_REQUIRED,
        ]
        status_vals = list(active_statuses) + [s.value for s in active_statuses]
        stmt = (
            select(BrowserSession)
            .where(
                BrowserSession.status.in_(status_vals),
                BrowserSession.handoff_expires_at <= effective_cutoff,
            )
            .order_by(BrowserSession.handoff_expires_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
