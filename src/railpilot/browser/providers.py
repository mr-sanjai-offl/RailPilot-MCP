"""Browser provider abstraction and test implementations."""

import logging
import uuid
from datetime import UTC, datetime
from typing import Any, Protocol, runtime_checkable

from railpilot.browser.enums import BrowserSessionStatus

logger = logging.getLogger(__name__)


@runtime_checkable
class BrowserProvider(Protocol):
    """Protocol defining browser provider capabilities for handoff session lifecycle."""

    async def create_session(
        self,
        session_id: uuid.UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Initialize provider session with sanitized booking context."""
        ...

    async def get_session_status(
        self,
        session_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Fetch live provider session status."""
        ...

    async def close_session(
        self,
        session_id: uuid.UUID,
    ) -> bool:
        """Close live provider browser session resources."""
        ...


class MockBrowserProvider:
    """In-memory mock provider for automated integration testing without a real browser."""

    def __init__(self) -> None:
        self.sessions: dict[uuid.UUID, dict[str, Any]] = {}

    async def create_session(
        self,
        session_id: uuid.UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Record mock session creation."""
        self.sessions[session_id] = {
            "session_id": str(session_id),
            "status": BrowserSessionStatus.READY.value,
            "context": context,
            "created_at": datetime.now(UTC).isoformat(),
            "closed": False,
        }
        logger.debug("MockBrowserProvider created session %s", session_id)
        return self.sessions[session_id]

    async def get_session_status(
        self,
        session_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Return tracked mock session status."""
        if session_id not in self.sessions:
            return {"status": BrowserSessionStatus.FAILED.value, "error": "SESSION_NOT_FOUND"}
        return self.sessions[session_id]

    async def close_session(
        self,
        session_id: uuid.UUID,
    ) -> bool:
        """Mark mock session as closed."""
        if session_id in self.sessions:
            self.sessions[session_id]["status"] = BrowserSessionStatus.CLOSED.value
            self.sessions[session_id]["closed"] = True
            logger.debug("MockBrowserProvider closed session %s", session_id)
            return True
        return False

    # Mock test helpers
    def simulate_open(self, session_id: uuid.UUID) -> None:
        """Simulate user opening the browser session."""
        if session_id in self.sessions:
            self.sessions[session_id]["status"] = BrowserSessionStatus.USER_OPENED.value

    def simulate_action_required(self, session_id: uuid.UUID) -> None:
        """Simulate browser reaching human action step (CAPTCHA/Payment)."""
        if session_id in self.sessions:
            self.sessions[session_id]["status"] = BrowserSessionStatus.USER_ACTION_REQUIRED.value

    def simulate_complete(self, session_id: uuid.UUID) -> None:
        """Simulate user finishing booking."""
        if session_id in self.sessions:
            self.sessions[session_id]["status"] = BrowserSessionStatus.COMPLETED.value


class HumanBrowserProvider:
    """Production provider preparing user-controlled handoffs without autonomous action.

    Guarantees:
    - Never automates credentials or passwords.
    - Never automates CAPTCHA solving or bypass.
    - Never automates payment submission.
    - Leaves execution entirely to the authenticated human user.
    """

    async def create_session(
        self,
        session_id: uuid.UUID,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Prepare human-controlled browser session instructions."""
        logger.info("HumanBrowserProvider initialized handoff session %s", session_id)
        return {
            "session_id": str(session_id),
            "status": BrowserSessionStatus.READY.value,
            "handoff_mode": "human_controlled",
            "context": context,
        }

    async def get_session_status(
        self,
        session_id: uuid.UUID,
    ) -> dict[str, Any]:
        """Return human-controlled session status."""
        return {
            "session_id": str(session_id),
            "status": BrowserSessionStatus.READY.value,
            "handoff_mode": "human_controlled",
        }

    async def close_session(
        self,
        session_id: uuid.UUID,
    ) -> bool:
        """Acknowledge closing of handoff session."""
        logger.info("HumanBrowserProvider closed handoff session %s", session_id)
        return True
