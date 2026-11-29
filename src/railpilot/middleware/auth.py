"""Authentication extraction and security principal binding middleware."""

import logging
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from railpilot.auth.context import reset_current_principal, set_current_principal
from railpilot.auth.provider import get_auth_provider
from railpilot.config import Settings, get_settings
from railpilot.exceptions import AuthenticationError

logger = logging.getLogger(__name__)


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Binds verified AuthenticatedPrincipal to the current request coroutine context."""

    def __init__(self, app: object, settings: Settings | None = None) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self.settings = settings or get_settings()
        self.provider = get_auth_provider(self.settings)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        # Extract API key from header or bearer token
        api_key = request.headers.get(self.settings.API_KEY_HEADER)
        auth_header = request.headers.get("Authorization")
        bearer_token = None
        if auth_header and auth_header.startswith("Bearer "):
            bearer_token = auth_header[7:].strip()

        # Public paths exempt from required authentication
        public_paths = {
            "/health",
            "/ready",
            "/ui",
            "/app",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
        }
        is_public = request.url.path in public_paths

        try:
            principal = await self.provider.authenticate(
                api_key=api_key,
                bearer_token=bearer_token,
            )
            token = set_current_principal(principal)
        except AuthenticationError as exc:
            if is_public or not self.settings.AUTH_ENABLED or self.settings.is_testing:
                token = set_current_principal(None)
            else:
                return JSONResponse(
                    status_code=401,
                    content={
                        "status": "error",
                        "error": {
                            "code": exc.code,
                            "message": exc.message,
                        },
                    },
                )

        try:
            return await call_next(request)
        finally:
            reset_current_principal(token)
