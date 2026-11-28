"""Unit tests for JobStateMachine transition rules."""

import pytest

from railpilot.exceptions import InvalidJobStateTransitionError
from railpilot.scheduler.enums import JobStatus
from railpilot.scheduler.state_machine import JobStateMachine


def test_valid_sequential_job_transitions():
    """Verify standard happy-path lifecycle progression."""
    # SCHEDULED -> PREPARING
    JobStateMachine.validate_transition(JobStatus.SCHEDULED, JobStatus.PREPARING)
    # PREPARING -> READY_FOR_HANDOFF
    JobStateMachine.validate_transition(JobStatus.PREPARING, JobStatus.READY_FOR_HANDOFF)
    # READY_FOR_HANDOFF -> USER_ACTION_REQUIRED
    JobStateMachine.validate_transition(JobStatus.READY_FOR_HANDOFF, JobStatus.USER_ACTION_REQUIRED)
    # USER_ACTION_REQUIRED -> COMPLETED
    JobStateMachine.validate_transition(JobStatus.USER_ACTION_REQUIRED, JobStatus.COMPLETED)


def test_valid_cancellation_and_failure_transitions():
    """Verify cancellation and failure paths."""
    # Cancellation from SCHEDULED
    JobStateMachine.validate_transition(JobStatus.SCHEDULED, JobStatus.CANCELLED)
    # Cancellation from USER_ACTION_REQUIRED
    JobStateMachine.validate_transition(JobStatus.USER_ACTION_REQUIRED, JobStatus.CANCELLED)

    # Failure from SCHEDULED and PREPARING
    JobStateMachine.validate_transition(JobStatus.SCHEDULED, JobStatus.FAILED)
    JobStateMachine.validate_transition(JobStatus.PREPARING, JobStatus.FAILED)

    # Expiration from SCHEDULED
    JobStateMachine.validate_transition(JobStatus.SCHEDULED, JobStatus.EXPIRED)


@pytest.mark.parametrize(
    ("source", "target"),
    [
        (JobStatus.SCHEDULED, JobStatus.COMPLETED),
        (JobStatus.SCHEDULED, JobStatus.READY_FOR_HANDOFF),
        (JobStatus.PREPARING, JobStatus.COMPLETED),
        (JobStatus.PREPARING, JobStatus.CANCELLED),
        (JobStatus.COMPLETED, JobStatus.SCHEDULED),
        (JobStatus.CANCELLED, JobStatus.PREPARING),
        (JobStatus.FAILED, JobStatus.SCHEDULED),
        (JobStatus.EXPIRED, JobStatus.PREPARING),
    ],
)
def test_illegal_job_state_transitions_raise_error(source: JobStatus, target: JobStatus):
    """Verify illegal transitions raise InvalidJobStateTransitionError."""
    assert JobStateMachine.can_transition(source, target) is False
    with pytest.raises(InvalidJobStateTransitionError):
        JobStateMachine.validate_transition(source, target)


def test_terminal_and_cancellable_states():
    """Verify terminal and cancellable state checks."""
    assert JobStateMachine.is_terminal(JobStatus.COMPLETED) is True
    assert JobStateMachine.is_terminal(JobStatus.CANCELLED) is True
    assert JobStateMachine.is_terminal(JobStatus.FAILED) is True
    assert JobStateMachine.is_terminal(JobStatus.EXPIRED) is True
    assert JobStateMachine.is_terminal(JobStatus.SCHEDULED) is False

    assert JobStateMachine.is_cancellable(JobStatus.SCHEDULED) is True
    assert JobStateMachine.is_cancellable(JobStatus.USER_ACTION_REQUIRED) is True
    assert JobStateMachine.is_cancellable(JobStatus.PREPARING) is False
    assert JobStateMachine.is_cancellable(JobStatus.COMPLETED) is False
