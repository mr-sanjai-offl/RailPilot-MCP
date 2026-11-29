"""Deterministic state machine governing browser handoff session lifecycles."""

import logging

from railpilot.browser.enums import BrowserSessionStatus
from railpilot.exceptions import InvalidBrowserSessionTransitionError

logger = logging.getLogger(__name__)

# Directed transition adjacency matrix for browser handoff sessions
ALLOWED_SESSION_TRANSITIONS: dict[BrowserSessionStatus, set[BrowserSessionStatus]] = {
    BrowserSessionStatus.CREATED: {
        BrowserSessionStatus.READY,
        BrowserSessionStatus.CLOSED,
        BrowserSessionStatus.EXPIRED,
        BrowserSessionStatus.FAILED,
    },
    BrowserSessionStatus.READY: {
        BrowserSessionStatus.USER_OPENED,
        BrowserSessionStatus.USER_ACTION_REQUIRED,
        BrowserSessionStatus.CLOSED,
        BrowserSessionStatus.EXPIRED,
        BrowserSessionStatus.FAILED,
    },
    BrowserSessionStatus.USER_OPENED: {
        BrowserSessionStatus.USER_ACTION_REQUIRED,
        BrowserSessionStatus.COMPLETED,
        BrowserSessionStatus.CLOSED,
        BrowserSessionStatus.EXPIRED,
        BrowserSessionStatus.FAILED,
    },
    BrowserSessionStatus.USER_ACTION_REQUIRED: {
        BrowserSessionStatus.COMPLETED,
        BrowserSessionStatus.CLOSED,
        BrowserSessionStatus.EXPIRED,
        BrowserSessionStatus.FAILED,
    },
    BrowserSessionStatus.COMPLETED: set(),
    BrowserSessionStatus.CLOSED: set(),
    BrowserSessionStatus.EXPIRED: set(),
    BrowserSessionStatus.FAILED: set(),
}

TERMINAL_SESSION_STATES: frozenset[BrowserSessionStatus] = frozenset(
    {
        BrowserSessionStatus.COMPLETED,
        BrowserSessionStatus.CLOSED,
        BrowserSessionStatus.EXPIRED,
        BrowserSessionStatus.FAILED,
    }
)

CLOSABLE_SESSION_STATES: frozenset[BrowserSessionStatus] = frozenset(
    {
        BrowserSessionStatus.CREATED,
        BrowserSessionStatus.READY,
        BrowserSessionStatus.USER_OPENED,
        BrowserSessionStatus.USER_ACTION_REQUIRED,
    }
)


class BrowserSessionStateMachine:
    """Validates and enforces deterministic transitions for browser handoff sessions."""

    @classmethod
    def can_transition(
        cls,
        current_state: BrowserSessionStatus,
        target_state: BrowserSessionStatus,
    ) -> bool:
        """Check if transition from current_state to target_state is allowed."""
        return target_state in ALLOWED_SESSION_TRANSITIONS.get(current_state, set())

    @classmethod
    def is_terminal(cls, state: BrowserSessionStatus) -> bool:
        """Check if state is terminal."""
        return state in TERMINAL_SESSION_STATES

    @classmethod
    def is_closable(cls, state: BrowserSessionStatus) -> bool:
        """Check if state can be closed by user or system."""
        return state in CLOSABLE_SESSION_STATES

    @classmethod
    def validate_transition(
        cls,
        current_state: BrowserSessionStatus,
        target_state: BrowserSessionStatus,
    ) -> None:
        """Validate whether a transition from current_state to target_state is permitted."""
        allowed = ALLOWED_SESSION_TRANSITIONS.get(current_state, set())
        if target_state not in allowed:
            permitted = sorted([s.value for s in allowed])
            logger.warning(
                "Illegal browser session transition attempted: '%s' -> '%s'. Permitted: %s",
                current_state.value,
                target_state.value,
                permitted,
            )
            raise InvalidBrowserSessionTransitionError(
                f"Cannot transition browser session from '{current_state.value}' to '{target_state.value}'. "
                f"Permitted next states: {permitted}",
                details={
                    "current_state": current_state.value,
                    "target_state": target_state.value,
                    "permitted_next_states": permitted,
                },
            )
