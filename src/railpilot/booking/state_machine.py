"""Deterministic booking state machine enforcing workflow transition rules."""

from railpilot.exceptions import InvalidStateTransitionError
from railpilot.schemas.enums import BookingWorkflowState

# Directed adjacency matrix of allowed state transitions
ALLOWED_TRANSITIONS: dict[BookingWorkflowState, set[BookingWorkflowState]] = {
    BookingWorkflowState.IDLE: {
        BookingWorkflowState.COLLECTING_DETAILS,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.COLLECTING_DETAILS: {
        BookingWorkflowState.COLLECTING_DETAILS,
        BookingWorkflowState.DETAILS_COMPLETE,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.DETAILS_COMPLETE: {
        BookingWorkflowState.SEARCHING,
        BookingWorkflowState.COLLECTING_DETAILS,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.SEARCHING: {
        BookingWorkflowState.SEARCHING,
        BookingWorkflowState.TRAIN_SELECTED,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.TRAIN_SELECTED: {
        BookingWorkflowState.PASSENGERS_READY,
        BookingWorkflowState.SEARCHING,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.PASSENGERS_READY: {
        BookingWorkflowState.REVIEW,
        BookingWorkflowState.PASSENGERS_READY,
        BookingWorkflowState.TRAIN_SELECTED,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.REVIEW: {
        BookingWorkflowState.USER_CONFIRMED,
        BookingWorkflowState.PASSENGERS_READY,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.USER_CONFIRMED: {
        BookingWorkflowState.BOOKING_HANDOFF,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.BOOKING_HANDOFF: {
        BookingWorkflowState.COMPLETED,
        BookingWorkflowState.FAILED,
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.FAILED: {
        BookingWorkflowState.CANCELLED,
    },
    BookingWorkflowState.COMPLETED: set(),  # Terminal state
    BookingWorkflowState.CANCELLED: set(),  # Terminal state
}


class BookingStateMachine:
    """Enforces deterministic workflow transitions for train bookings."""

    @staticmethod
    def can_transition(
        current_state: BookingWorkflowState, target_state: BookingWorkflowState
    ) -> bool:
        """Check if transitioning from current_state to target_state is legal."""
        allowed = ALLOWED_TRANSITIONS.get(current_state, set())
        return target_state in allowed

    @classmethod
    def transition(
        cls, current_state: BookingWorkflowState, target_state: BookingWorkflowState
    ) -> BookingWorkflowState:
        """Perform transition or raise InvalidStateTransitionError."""
        if not cls.can_transition(current_state, target_state):
            allowed_names = [s.value for s in ALLOWED_TRANSITIONS.get(current_state, set())]
            raise InvalidStateTransitionError(
                f"Cannot transition booking workflow from '{current_state.value}' to '{target_state.value}'. "
                f"Permitted next states: {allowed_names or 'None (Terminal state)'}",
                details={
                    "current_state": current_state.value,
                    "target_state": target_state.value,
                    "allowed_transitions": allowed_names,
                },
            )
        return target_state

    @staticmethod
    def get_allowed_transitions(
        current_state: BookingWorkflowState,
    ) -> set[BookingWorkflowState]:
        """Return the set of valid next states for a given state."""
        return ALLOWED_TRANSITIONS.get(current_state, set())
