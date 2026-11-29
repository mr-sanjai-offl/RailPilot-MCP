"""Unit tests for BrowserSessionStateMachine transitions and states."""

import pytest

from railpilot.browser.enums import BrowserSessionStatus
from railpilot.browser.session import BrowserSessionStateMachine
from railpilot.exceptions import InvalidBrowserSessionTransitionError


def test_valid_sequential_browser_session_transitions():
    """Verify standard happy-path lifecycle transitions."""
    # CREATED -> READY
    BrowserSessionStateMachine.validate_transition(
        BrowserSessionStatus.CREATED, BrowserSessionStatus.READY
    )
    # READY -> USER_OPENED
    BrowserSessionStateMachine.validate_transition(
        BrowserSessionStatus.READY, BrowserSessionStatus.USER_OPENED
    )
    # READY -> USER_ACTION_REQUIRED
    BrowserSessionStateMachine.validate_transition(
        BrowserSessionStatus.READY, BrowserSessionStatus.USER_ACTION_REQUIRED
    )
    # USER_OPENED -> USER_ACTION_REQUIRED
    BrowserSessionStateMachine.validate_transition(
        BrowserSessionStatus.USER_OPENED, BrowserSessionStatus.USER_ACTION_REQUIRED
    )
    # USER_ACTION_REQUIRED -> COMPLETED
    BrowserSessionStateMachine.validate_transition(
        BrowserSessionStatus.USER_ACTION_REQUIRED, BrowserSessionStatus.COMPLETED
    )


def test_valid_cancellation_expiration_and_failure():
    """Verify closure, expiration, and failure transitions from all non-terminal states."""
    non_terminal_states = [
        BrowserSessionStatus.CREATED,
        BrowserSessionStatus.READY,
        BrowserSessionStatus.USER_OPENED,
        BrowserSessionStatus.USER_ACTION_REQUIRED,
    ]

    for state in non_terminal_states:
        # Each can transition to CLOSED
        BrowserSessionStateMachine.validate_transition(state, BrowserSessionStatus.CLOSED)
        # Each can transition to EXPIRED
        BrowserSessionStateMachine.validate_transition(state, BrowserSessionStatus.EXPIRED)
        # Each can transition to FAILED
        BrowserSessionStateMachine.validate_transition(state, BrowserSessionStatus.FAILED)


@pytest.mark.parametrize(
    ("source", "target"),
    [
        (BrowserSessionStatus.CREATED, BrowserSessionStatus.COMPLETED),
        (BrowserSessionStatus.READY, BrowserSessionStatus.COMPLETED),
        (BrowserSessionStatus.COMPLETED, BrowserSessionStatus.CREATED),
        (BrowserSessionStatus.COMPLETED, BrowserSessionStatus.USER_ACTION_REQUIRED),
        (BrowserSessionStatus.CLOSED, BrowserSessionStatus.READY),
        (BrowserSessionStatus.CLOSED, BrowserSessionStatus.USER_ACTION_REQUIRED),
        (BrowserSessionStatus.EXPIRED, BrowserSessionStatus.READY),
        (BrowserSessionStatus.EXPIRED, BrowserSessionStatus.COMPLETED),
        (BrowserSessionStatus.FAILED, BrowserSessionStatus.CREATED),
        (BrowserSessionStatus.FAILED, BrowserSessionStatus.COMPLETED),
    ],
)
def test_illegal_browser_session_transitions(
    source: BrowserSessionStatus, target: BrowserSessionStatus
):
    """Verify illegal transitions raise InvalidBrowserSessionTransitionError."""
    assert BrowserSessionStateMachine.can_transition(source, target) is False
    with pytest.raises(InvalidBrowserSessionTransitionError):
        BrowserSessionStateMachine.validate_transition(source, target)


def test_terminal_and_closable_states():
    """Verify terminal and closable state checks."""
    assert BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.COMPLETED) is True
    assert BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.CLOSED) is True
    assert BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.EXPIRED) is True
    assert BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.FAILED) is True

    assert BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.CREATED) is False
    assert BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.READY) is False
    assert BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.USER_OPENED) is False
    assert (
        BrowserSessionStateMachine.is_terminal(BrowserSessionStatus.USER_ACTION_REQUIRED) is False
    )

    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.CREATED) is True
    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.READY) is True
    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.USER_OPENED) is True
    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.USER_ACTION_REQUIRED) is True

    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.COMPLETED) is False
    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.CLOSED) is False
    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.EXPIRED) is False
    assert BrowserSessionStateMachine.is_closable(BrowserSessionStatus.FAILED) is False
