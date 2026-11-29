"""HTTP request rate limiting middleware for FastAPI."""

import logging
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from railpilot.auth.context import get_current_principal
from railpilot.config import Settings, get_settings
from railpilot.security.rate_limiter import get_rate_limiter

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enforces per-client and per-user request limits with 429 error responses."""

    def __init__(self, app: object, settings: Settings | None = None) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self.settings = settings or get_settings()
        self.limiter = get_rate_limiter(settings=self.settings)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if not self.settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        # Health probes and metrics are exempt from external rate limits
        exempt_paths = {"/health", "/ready", "/metrics"}
        if request.url.path in exempt_paths:
            return await call_next(request)

        # Determine client identifier: authenticated user_id, or client IP
        principal = get_current_principal()
        if principal is not None:
            identifier = f"user:{principal.user_id}"
        else:
            client_host = request.client.host if request.client else "unknown"
            identifier = f"ip:{client_host}"

        allowed, count, retry_after = await self.limiter.check_rate_limit(
            identifier=identifier,
            limit=self.settings.RATE_LIMIT_REQUESTS,
            window_seconds=self.settings.RATE_LIMIT_WINDOW_SECONDS,
            scope="http",
        )

        if not allowed:
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={
                    "status": "error",
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": f"Too many requests. Please retry in {retry_after} seconds.",
                    },
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.settings.RATE_LIMIT_REQUESTS)
        response.headers["X-RateLimit-Remaining"] = str(
            max(0, self.settings.RATE_LIMIT_REQUESTS - count)
        )
        return response
