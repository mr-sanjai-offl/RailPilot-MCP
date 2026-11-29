"""Unit tests for Phase 07 security hardening, authentication, rate limiting, and config."""

from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from starlette.requests import Request
from starlette.responses import Response

from railpilot.auth.authorization import (
    require_authenticated_user,
    require_booking_owner,
    require_browser_session_owner,
    require_role,
    require_scheduled_job_owner,
    require_scope,
)
from railpilot.auth.context import (
    reset_current_principal,
    resolve_authenticated_user_id,
    set_current_principal,
)
from railpilot.auth.models import AuthenticatedPrincipal
from railpilot.auth.provider import ApiKeyAuthenticationProvider
from railpilot.config import Settings
from railpilot.exceptions import (
    AuthenticationError,
    AuthorizationError,
    RateLimitExceededError,
)
from railpilot.middleware.security import (
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
)
from railpilot.security.rate_limiter import RateLimiter


def test_production_config_fail_fast_on_insecure_secret() -> None:
    """Production mode must reject default dev secret key."""
    settings = Settings(
        APP_ENV="production",
        SECRET_KEY="dev-insecure-secret-key-change-in-production-min-32-chars",
        DATABASE_URL="postgresql+asyncpg://admin:pass@remote-host:5432/railpilot",
    )
    with pytest.raises(ValueError, match="default insecure SECRET_KEY"):
        settings.validate_for_production()


def test_production_config_fail_fast_on_short_secret() -> None:
    """Production mode must reject secret keys under 32 characters."""
    settings = Settings(
        APP_ENV="production",
        SECRET_KEY="too-short-secret",
        DATABASE_URL="postgresql+asyncpg://admin:pass@remote-host:5432/railpilot",
    )
    with pytest.raises(ValueError, match="at least 32 characters"):
        settings.validate_for_production()


def test_production_config_fail_fast_on_wildcard_cors() -> None:
    """Production mode must reject wildcard CORS."""
    settings = Settings(
        APP_ENV="production",
        SECRET_KEY="a-very-long-and-secure-random-production-key-here",
        CORS_ALLOWED_ORIGINS=["*"],
        DATABASE_URL="postgresql+asyncpg://admin:pass@remote-host:5432/railpilot",
    )
    with pytest.raises(ValueError, match="Wildcard"):
        settings.validate_for_production()


def test_production_config_fail_fast_on_dev_postgres_url() -> None:
    """Production mode must reject default local postgres credentials."""
    settings = Settings(
        APP_ENV="production",
        SECRET_KEY="a-very-long-and-secure-random-production-key-here",
        DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/railpilot_dev",
    )
    with pytest.raises(ValueError, match="default local development credentials"):
        settings.validate_for_production()


def test_valid_production_config() -> None:
    """Valid production settings instantiate cleanly."""
    settings = Settings(
        APP_ENV="production",
        SECRET_KEY="a-very-long-and-secure-random-production-key-here-12345",
        CORS_ALLOWED_ORIGINS=["https://app.railpilot.dev"],
        DATABASE_URL="postgresql+asyncpg://prod_user:strong_pwd@prod-db.internal:5432/railpilot_prod",
    )
    assert settings.is_production is True
    assert settings.is_development is False


@pytest.mark.asyncio
async def test_api_key_authentication_provider() -> None:
    """API key provider derives deterministic authenticated principal."""
    settings = Settings(
        SECRET_KEY="test-secret-key-for-hashing-purposes-123",
        AUTH_ENABLED=True,
    )
    provider = ApiKeyAuthenticationProvider(settings)

    # Valid API key
    principal = await provider.authenticate(api_key="valid-test-key-with-sufficient-length")
    assert principal.is_authenticated is True
    assert isinstance(principal.user_id, UUID)
    assert "user" in principal.roles

    # Admin key
    admin_principal = await provider.authenticate(api_key="adm_super_admin_secret_key_12345")
    assert admin_principal.has_role("admin") is True


def test_authorization_guards() -> None:
    """Ownership and permission guards enforce strict security rules."""
    user_a = uuid4()
    user_b = uuid4()

    principal = AuthenticatedPrincipal(
        user_id=user_a,
        roles=("user",),
        scopes=("booking:read", "booking:write"),
    )

    # require_authenticated_user
    assert require_authenticated_user(principal).user_id == user_a
    with pytest.raises(AuthenticationError):
        require_authenticated_user(None)

    # require_scope
    require_scope("booking:read", principal)
    with pytest.raises(AuthorizationError):
        require_scope("admin:delete", principal)

    # require_role
    require_role("user", principal)
    with pytest.raises(AuthorizationError):
        require_role("admin", principal)

    # Ownership checks
    mock_booking = MagicMock(user_id=user_a, id=uuid4())
    require_booking_owner(user_a, mock_booking)
    with pytest.raises(AuthorizationError):
        require_booking_owner(user_b, mock_booking)

    mock_session = MagicMock(user_id=user_a, id=uuid4())
    require_browser_session_owner(user_a, mock_session)
    with pytest.raises(AuthorizationError):
        require_browser_session_owner(user_b, mock_session)

    mock_job = MagicMock(user_id=user_a, id=uuid4())
    require_scheduled_job_owner(user_a, mock_job)
    with pytest.raises(AuthorizationError):
        require_scheduled_job_owner(user_b, mock_job)


def test_principal_context_resolution() -> None:
    """resolve_authenticated_user_id validates caller against active context."""
    user_a = uuid4()
    user_b = uuid4()
    principal = AuthenticatedPrincipal(user_id=user_a)

    token = set_current_principal(principal)
    try:
        # Same user passes
        resolved = resolve_authenticated_user_id(user_a)
        assert resolved == user_a

        # None resolves to active principal
        assert resolve_authenticated_user_id(None) == user_a

        # Attempting to impersonate user_b fails
        with pytest.raises(AuthorizationError):
            resolve_authenticated_user_id(user_b)
    finally:
        reset_current_principal(token)


@pytest.mark.asyncio
async def test_rate_limiter_enforcement() -> None:
    """Rate limiter allows requests within threshold and blocks beyond quota."""
    mock_redis = MagicMock()
    mock_client = AsyncMock()
    mock_redis.get_client = AsyncMock(return_value=mock_client)

    settings = Settings(
        RATE_LIMIT_ENABLED=True, RATE_LIMIT_REQUESTS=2, RATE_LIMIT_WINDOW_SECONDS=60
    )
    limiter = RateLimiter(redis_manager=mock_redis, settings=settings)

    # 1st request
    mock_client.incr = AsyncMock(return_value=1)
    allowed, count, _ = await limiter.check_rate_limit("test-client", limit=2)
    assert allowed is True
    assert count == 1

    # 2nd request
    mock_client.incr = AsyncMock(return_value=2)
    allowed, count, _ = await limiter.check_rate_limit("test-client", limit=2)
    assert allowed is True
    assert count == 2

    # 3rd request exceeds limit
    mock_client.incr = AsyncMock(return_value=3)
    allowed, count, retry_after = await limiter.check_rate_limit("test-client", limit=2)
    assert allowed is False
    assert count == 3
    assert retry_after > 0

    with pytest.raises(RateLimitExceededError):
        await limiter.enforce("test-client", limit=2)


@pytest.mark.asyncio
async def test_security_headers_middleware() -> None:
    """SecurityHeadersMiddleware attaches strict production headers."""
    app_mock = MagicMock()
    middleware = SecurityHeadersMiddleware(app_mock)

    request = MagicMock(spec=Request)

    async def call_next(_req: Request) -> Response:
        return Response(content="ok", media_type="text/plain")

    response = await middleware.dispatch(request, call_next)
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in response.headers
    assert "Permissions-Policy" in response.headers


@pytest.mark.asyncio
async def test_request_size_limit_middleware() -> None:
    """RequestSizeLimitMiddleware rejects oversized payloads with 413."""
    app_mock = MagicMock()
    settings = Settings(MAX_REQUEST_BODY_BYTES=100)
    middleware = RequestSizeLimitMiddleware(app_mock, settings=settings)

    request = MagicMock(spec=Request)
    request.headers = {"content-length": "200"}

    async def call_next(_req: Request) -> Response:
        return Response(content="should not be reached")

    response = await middleware.dispatch(request, call_next)
    assert response.status_code == 413
