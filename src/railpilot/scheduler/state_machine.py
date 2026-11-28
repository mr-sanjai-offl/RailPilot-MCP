"""Deterministic state machine enforcing scheduled job lifecycle transitions."""

import logging

from railpilot.exceptions import InvalidJobStateTransitionError
from railpilot.scheduler.enums import JobStatus

logger = logging.getLogger(__name__)

# Directed adjacency matrix of allowed job transitions
ALLOWED_JOB_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.SCHEDULED: {
        JobStatus.PREPARING,
        JobStatus.CANCELLED,
        JobStatus.FAILED,
        JobStatus.EXPIRED,
    },
    JobStatus.PREPARING: {
        JobStatus.READY_FOR_HANDOFF,
        JobStatus.FAILED,
    },
    JobStatus.READY_FOR_HANDOFF: {
        JobStatus.USER_ACTION_REQUIRED,
        JobStatus.FAILED,
    },
    JobStatus.USER_ACTION_REQUIRED: {
        JobStatus.COMPLETED,
        JobStatus.CANCELLED,
        JobStatus.FAILED,
        JobStatus.EXPIRED,
    },
    JobStatus.COMPLETED: set(),
    JobStatus.CANCELLED: set(),
    JobStatus.FAILED: set(),
    JobStatus.EXPIRED: set(),
}

TERMINAL_STATES: frozenset[JobStatus] = frozenset(
    {
        JobStatus.COMPLETED,
        JobStatus.CANCELLED,
        JobStatus.FAILED,
        JobStatus.EXPIRED,
    }
)

CANCELLABLE_STATES: frozenset[JobStatus] = frozenset(
    {
        JobStatus.SCHEDULED,
        JobStatus.USER_ACTION_REQUIRED,
    }
)


class JobStateMachine:
    """Enforces deterministic transitions for scheduled automation jobs."""

    @staticmethod
    def can_transition(current_state: JobStatus, target_state: JobStatus) -> bool:
        """Check if transitioning from current_state to target_state is permitted."""
        allowed = ALLOWED_JOB_TRANSITIONS.get(current_state, set())
        return target_state in allowed

    @staticmethod
    def validate_transition(current_state: JobStatus, target_state: JobStatus) -> None:
        """Validate transition or raise InvalidJobStateTransitionError."""
        if not JobStateMachine.can_transition(current_state, target_state):
            msg = (
                f"Illegal job state transition from {current_state.value} to {target_state.value}."
            )
            logger.warning(msg)
            raise InvalidJobStateTransitionError(
                msg,
                details={
                    "current_state": current_state.value,
                    "target_state": target_state.value,
                    "allowed_transitions": [
                        s.value for s in ALLOWED_JOB_TRANSITIONS.get(current_state, set())
                    ],
                },
            )

    @staticmethod
    def is_terminal(state: JobStatus) -> bool:
        """Check if state is terminal (no further transitions allowed)."""
        return state in TERMINAL_STATES

    @staticmethod
    def is_cancellable(state: JobStatus) -> bool:
        """Check if job can be cancelled in its current state."""
        return state in CANCELLABLE_STATES
