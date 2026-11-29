"""Centralized authorization guards and ownership checks for RailPilot."""

from typing import Any
from uuid import UUID

from railpilot.auth.context import get_current_principal
from railpilot.auth.models import AuthenticatedPrincipal
from railpilot.exceptions import AuthenticationError, AuthorizationError


def require_authenticated_user(
    principal: AuthenticatedPrincipal | None = None,
) -> AuthenticatedPrincipal:
    """Ensure an active authenticated principal exists; raise AuthenticationError if missing."""
    active = principal or get_current_principal()
    if active is None or not active.is_authenticated:
        raise AuthenticationError("Authentication required for this operation.")
    return active


def require_booking_owner(user_id: UUID, booking: Any) -> None:
    """Verify that the booking belongs strictly to user_id."""
    if booking.user_id != user_id:
        raise AuthorizationError(
            f"User {user_id} is not authorized to access booking {booking.id}."
        )


def require_browser_session_owner(user_id: UUID, session: Any) -> None:
    """Verify that the browser session belongs strictly to user_id."""
    if session.user_id != user_id:
        raise AuthorizationError(
            f"User {user_id} is not authorized to access browser session {session.id}."
        )


def require_scheduled_job_owner(user_id: UUID, job: Any) -> None:
    """Verify that the scheduled Tatkal job belongs strictly to user_id."""
    if job.user_id != user_id:
        raise AuthorizationError(
            f"User {user_id} is not authorized to access scheduled job {job.id}."
        )


def require_scope(required_scope: str, principal: AuthenticatedPrincipal | None = None) -> None:
    """Verify that the principal possesses the required permission scope."""
    active = require_authenticated_user(principal)
    if not active.has_scope(required_scope):
        raise AuthorizationError(f"Missing required permission scope: {required_scope}")


def require_role(required_role: str, principal: AuthenticatedPrincipal | None = None) -> None:
    """Verify that the principal possesses the required role."""
    active = require_authenticated_user(principal)
    if not active.has_role(required_role):
        raise AuthorizationError(f"Missing required security role: {required_role}")
