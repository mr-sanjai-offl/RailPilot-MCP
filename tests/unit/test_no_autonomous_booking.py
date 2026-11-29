"""Security regression tests verifying NO autonomous booking, CAPTCHA, or payment bypass exists."""

import inspect
from uuid import uuid4

import pytest

from railpilot.booking.state_machine import BookingStateMachine
from railpilot.browser.providers import HumanBrowserProvider
from railpilot.scheduler.enums import JobStatus
from railpilot.scheduler.state_machine import JobStateMachine


def test_no_autonomous_payment_or_captcha_methods() -> None:
    """Audit domain classes to guarantee absence of autonomous transaction methods."""
    forbidden_terms = [
        "solve_captcha",
        "bypass_captcha",
        "auto_pay",
        "submit_payment",
        "intercept_otp",
        "auto_submit_irctc",
        "bypass_bot_detection",
    ]

    from railpilot.booking.service import BookingService
    from railpilot.browser.service import BrowserHandoffService
    from railpilot.scheduler.service import TatkalSchedulerService

    for service_cls in (BookingService, BrowserHandoffService, TatkalSchedulerService):
        methods = [
            m[0].lower() for m in inspect.getmembers(service_cls, predicate=inspect.isfunction)
        ]
        for term in forbidden_terms:
            assert not any(term in m for m in methods), (
                f"Forbidden autonomous method '{term}' found in {service_cls}"
            )


def test_booking_workflow_requires_human_handoff() -> None:
    """Booking state machine requires human handoff before final state."""
    from railpilot.schemas.enums import BookingWorkflowState

    state_machine = BookingStateMachine()
    allowed_transitions = state_machine.get_allowed_transitions(BookingWorkflowState.REVIEW)

    # In Phase 02/06, from REVIEW the next state is USER_CONFIRMED, which then leads to BOOKING_HANDOFF
    assert BookingWorkflowState.USER_CONFIRMED in allowed_transitions
    handoff_transitions = state_machine.get_allowed_transitions(BookingWorkflowState.USER_CONFIRMED)
    assert BookingWorkflowState.BOOKING_HANDOFF in handoff_transitions


def test_tatkal_scheduler_stops_at_user_action_required() -> None:
    """Tatkal scheduler machine guarantees human-in-the-loop terminal handoff."""
    assert JobStateMachine.is_terminal(JobStatus.USER_ACTION_REQUIRED) is False
    assert (
        JobStateMachine.can_transition(JobStatus.READY_FOR_HANDOFF, JobStatus.USER_ACTION_REQUIRED)
        is True
    )
    # Verify job does not transition directly from PREPARING to COMPLETED without human step
    assert JobStateMachine.can_transition(JobStatus.PREPARING, JobStatus.COMPLETED) is False


@pytest.mark.asyncio
async def test_browser_session_human_provider_never_automates() -> None:
    """HumanBrowserProvider generates user link and never executes headless browser actions."""
    provider = HumanBrowserProvider()
    session_data = await provider.create_session(uuid4(), {"train": "12674"})
    assert session_data["status"] == "READY"
    assert session_data["handoff_mode"] == "human_controlled"

    # Verify provider does not possess autonomous execution methods
    assert not hasattr(provider, "click_element")
    assert not hasattr(provider, "fill_captcha")
    assert not hasattr(provider, "submit_payment")
