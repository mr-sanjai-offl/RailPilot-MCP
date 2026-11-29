"""Request-scoped security principal context using ContextVar."""

import contextvars
from uuid import UUID

from railpilot.auth.models import AuthenticatedPrincipal
from railpilot.config import get_settings
from railpilot.exceptions import AuthenticationError, AuthorizationError

_current_principal: contextvars.ContextVar[AuthenticatedPrincipal | None] = contextvars.ContextVar(
    "current_principal",
    default=None,
)


def set_current_principal(
    principal: AuthenticatedPrincipal | None,
) -> contextvars.Token[AuthenticatedPrincipal | None]:
    """Set the authenticated principal for the current coroutine context."""
    return _current_principal.set(principal)


def reset_current_principal(token: contextvars.Token[AuthenticatedPrincipal | None]) -> None:
    """Reset the principal context back to its previous state."""
    _current_principal.reset(token)


def get_current_principal() -> AuthenticatedPrincipal | None:
    """Retrieve the currently active authenticated principal, if set."""
    return _current_principal.get()


def resolve_authenticated_user_id(requested_user_id: UUID | None = None) -> UUID:
    """Resolve and enforce identity for the active operation.

    Rules:
    1. If an authenticated principal exists:
       - If requested_user_id is passed, it must match principal.user_id (unless principal has 'admin' role).
       - If requested_user_id is not passed, returns principal.user_id.
    2. If no principal exists:
       - If in production or AUTH_ENABLED is True: raises AuthenticationError.
       - If in development/testing: allows requested_user_id if provided.
    """
    settings = get_settings()
    principal = get_current_principal()

    if principal is not None:
        if requested_user_id is not None and principal.user_id != requested_user_id:
            if not principal.has_role("admin"):
                raise AuthorizationError(
                    f"Principal {principal.user_id} is not authorized to act on behalf of {requested_user_id}."
                )
        return principal.user_id

    # No active principal set
    if settings.is_production or (settings.AUTH_ENABLED and requested_user_id is None):
        raise AuthenticationError("Authenticated principal required for user-scoped operation.")

    if requested_user_id is not None:
        return requested_user_id

    raise AuthenticationError("No user identity could be resolved from context.")
