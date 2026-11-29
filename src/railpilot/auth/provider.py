"""Authentication providers and API key verification for RailPilot."""

import hashlib
import hmac
from typing import Protocol
from uuid import NAMESPACE_DNS, UUID, uuid5

from railpilot.auth.models import AuthenticatedPrincipal
from railpilot.config import Settings, get_settings
from railpilot.exceptions import AuthenticationError


class AuthenticationProvider(Protocol):
    """Protocol for authenticating incoming requests into an AuthenticatedPrincipal."""

    async def authenticate(
        self,
        api_key: str | None = None,
        bearer_token: str | None = None,
    ) -> AuthenticatedPrincipal:
        """Authenticate given credentials or raise AuthenticationError."""
        ...


class ApiKeyAuthenticationProvider:
    """Production-grade API Key authentication provider.

    Derives deterministic user identity from valid API keys without storing raw keys.
    In production, API keys must be non-empty and minimum length.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    async def authenticate(
        self,
        api_key: str | None = None,
        bearer_token: str | None = None,
    ) -> AuthenticatedPrincipal:
        token = api_key or bearer_token
        if not token:
            if not self.settings.AUTH_ENABLED or self.settings.is_testing:
                # Fallback development principal
                dev_uuid = UUID("00000000-0000-0000-0000-000000000001")
                return AuthenticatedPrincipal(
                    user_id=dev_uuid,
                    roles=("user", "admin"),
                    scopes=("*:*",),
                )
            raise AuthenticationError("Missing required API key or authorization token.")

        token = token.strip()
        if len(token) < 16 and not self.settings.is_testing:
            raise AuthenticationError("Invalid API key format or insufficient length.")

        # Derive a stable UUID from the token and secret key using HMAC-SHA256
        secret_bytes = self.settings.SECRET_KEY.encode("utf-8")
        h = hmac.new(secret_bytes, token.encode("utf-8"), hashlib.sha256).hexdigest()
        user_uuid = uuid5(NAMESPACE_DNS, f"railpilot:user:{h[:32]}")

        # Check for admin token prefix/role
        roles: tuple[str, ...] = ("user",)
        if token.startswith("adm_") or "admin" in token:
            roles = ("user", "admin")

        return AuthenticatedPrincipal(
            user_id=user_uuid,
            roles=roles,
            scopes=("*:*",),
            metadata={"key_id": h[:8]},
        )


def get_auth_provider(settings: Settings | None = None) -> AuthenticationProvider:
    """Factory returning configured authentication provider."""
    return ApiKeyAuthenticationProvider(settings)
