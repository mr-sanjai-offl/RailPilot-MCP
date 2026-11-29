"""Authentication and authorization package for RailPilot MCP."""

from railpilot.auth.authorization import (
    require_authenticated_user,
    require_booking_owner,
    require_browser_session_owner,
    require_role,
    require_scheduled_job_owner,
    require_scope,
)
from railpilot.auth.context import (
    get_current_principal,
    reset_current_principal,
    resolve_authenticated_user_id,
    set_current_principal,
)
from railpilot.auth.models import AuthenticatedPrincipal
from railpilot.auth.provider import (
    ApiKeyAuthenticationProvider,
    AuthenticationProvider,
    get_auth_provider,
)

__all__ = [
    "ApiKeyAuthenticationProvider",
    "AuthenticatedPrincipal",
    "AuthenticationProvider",
    "get_auth_provider",
    "get_current_principal",
    "require_authenticated_user",
    "require_booking_owner",
    "require_browser_session_owner",
    "require_role",
    "require_scheduled_job_owner",
    "require_scope",
    "reset_current_principal",
    "resolve_authenticated_user_id",
    "set_current_principal",
]
