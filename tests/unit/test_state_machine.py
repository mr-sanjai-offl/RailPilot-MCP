"""Unit tests for the deterministic booking workflow state machine."""

import pytest

from railpilot.booking.state_machine import BookingStateMachine
from railpilot.exceptions import InvalidStateTransitionError
from railpilot.schemas.enums import BookingWorkflowState


def test_valid_sequential_transitions() -> None:
    """Test the complete happy-path workflow sequence."""
    state = BookingWorkflowState.IDLE

    # IDLE -> COLLECTING_DETAILS
    state = BookingStateMachine.transition(state, BookingWorkflowState.COLLECTING_DETAILS)
    assert state == BookingWorkflowState.COLLECTING_DETAILS

    # COLLECTING_DETAILS -> DETAILS_COMPLETE
    state = BookingStateMachine.transition(state, BookingWorkflowState.DETAILS_COMPLETE)
    assert state == BookingWorkflowState.DETAILS_COMPLETE

    # DETAILS_COMPLETE -> SEARCHING
    state = BookingStateMachine.transition(state, BookingWorkflowState.SEARCHING)
    assert state == BookingWorkflowState.SEARCHING

    # SEARCHING -> TRAIN_SELECTED
    state = BookingStateMachine.transition(state, BookingWorkflowState.TRAIN_SELECTED)
    assert state == BookingWorkflowState.TRAIN_SELECTED

    # TRAIN_SELECTED -> PASSENGERS_READY
    state = BookingStateMachine.transition(state, BookingWorkflowState.PASSENGERS_READY)
    assert state == BookingWorkflowState.PASSENGERS_READY

    # PASSENGERS_READY -> REVIEW
    state = BookingStateMachine.transition(state, BookingWorkflowState.REVIEW)
    assert state == BookingWorkflowState.REVIEW

    # REVIEW -> USER_CONFIRMED
    state = BookingStateMachine.transition(state, BookingWorkflowState.USER_CONFIRMED)
    assert state == BookingWorkflowState.USER_CONFIRMED

    # USER_CONFIRMED -> BOOKING_HANDOFF
    state = BookingStateMachine.transition(state, BookingWorkflowState.BOOKING_HANDOFF)
    assert state == BookingWorkflowState.BOOKING_HANDOFF

    # BOOKING_HANDOFF -> COMPLETED
    state = BookingStateMachine.transition(state, BookingWorkflowState.COMPLETED)
    assert state == BookingWorkflowState.COMPLETED


@pytest.mark.parametrize(
    ("current", "illegal_target"),
    [
        (BookingWorkflowState.IDLE, BookingWorkflowState.COMPLETED),
        (BookingWorkflowState.IDLE, BookingWorkflowState.REVIEW),
        (BookingWorkflowState.SEARCHING, BookingWorkflowState.COMPLETED),
        (BookingWorkflowState.COLLECTING_DETAILS, BookingWorkflowState.BOOKING_HANDOFF),
        (BookingWorkflowState.COMPLETED, BookingWorkflowState.SEARCHING),
        (BookingWorkflowState.CANCELLED, BookingWorkflowState.IDLE),
    ],
)
def test_illegal_state_transitions_raise_error(
    current: BookingWorkflowState, illegal_target: BookingWorkflowState
) -> None:
    """Illegal state transitions must be rejected with InvalidStateTransitionError."""
    assert BookingStateMachine.can_transition(current, illegal_target) is False
    with pytest.raises(InvalidStateTransitionError) as exc:
        BookingStateMachine.transition(current, illegal_target)
    assert "Cannot transition" in str(exc.value)
