"""Main entrypoint for RailPilot FastAPI and MCP HTTP service."""

import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse

from railpilot.config import Settings, get_settings
from railpilot.database.session import get_db_manager
from railpilot.exceptions import (
    AuthenticationError,
    AuthorizationError,
    RailPilotError,
    RateLimitExceededError,
)
from railpilot.health import router as health_router
from railpilot.logging import get_logger, setup_logging
from railpilot.metrics import get_metrics_collector
from railpilot.middleware import (
    AuthenticationMiddleware,
    CorrelationIdMiddleware,
    RateLimitMiddleware,
    RequestSizeLimitMiddleware,
    SecurityHeadersMiddleware,
    get_current_request_id,
)
from railpilot.redis import get_redis_manager

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown lifecycle for dependencies."""
    settings = get_settings()
    setup_logging(settings)
    logger.info(
        "Starting %s v%s in %s mode", settings.APP_NAME, settings.APP_VERSION, settings.APP_ENV
    )

    # Initialize Database
    db_manager = get_db_manager()
    db_manager.initialize()
    await db_manager.prepare_extensions()

    # Initialize Redis
    redis_manager = get_redis_manager()
    redis_manager.initialize()

    yield

    # Clean shutdown
    logger.info("Shutting down %s resources...", settings.APP_NAME)
    await redis_manager.close()
    await db_manager.close()
    logger.info("%s shutdown complete.", settings.APP_NAME)


def create_app(settings: Settings | None = None) -> FastAPI:
    """FastAPI application factory."""
    app_settings = settings or get_settings()

    app = FastAPI(
        title=app_settings.APP_NAME,
        version=app_settings.APP_VERSION,
        description="Production-grade conversational railway booking platform MCP service",
        lifespan=lifespan,
        docs_url="/docs" if not app_settings.is_production else None,
        redoc_url="/redoc" if not app_settings.is_production else None,
    )

    # 1. Security & CORS Middlewares
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware, settings=app_settings)
    app.add_middleware(RequestSizeLimitMiddleware, settings=app_settings)
    app.add_middleware(RateLimitMiddleware, settings=app_settings)
    app.add_middleware(AuthenticationMiddleware, settings=app_settings)
    app.add_middleware(CorrelationIdMiddleware)

    # 2. HTTP Request Timing & Metric Tracking Middleware
    @app.middleware("http")
    async def metrics_middleware(request: Request, call_next: Any) -> Any:
        start_time = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start_time) * 1000
        get_metrics_collector().record_http_request(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(duration_ms, 2),
        )
        return response

    # 3. Health & Diagnostics Endpoints
    app.include_router(health_router)

    # 4. Metrics Endpoint (Section 23)
    @app.get("/metrics", include_in_schema=False)
    async def get_metrics(request: Request) -> Any:
        """Expose application metrics (supports Prometheus text format and JSON summary)."""
        collector = get_metrics_collector()
        accept_header = request.headers.get("accept", "")
        if "text/plain" in accept_header or request.query_params.get("format") == "prometheus":
            return PlainTextResponse(
                content=collector.format_prometheus(), media_type="text/plain; version=0.0.4"
            )
        return JSONResponse(content=collector.get_summary())

    # 5. MCP App Web UI Endpoint (Phase 03)
    app_dist_path = Path(__file__).resolve().parents[2] / "apps" / "mcp_app" / "dist" / "index.html"

    @app.get("/app", response_class=HTMLResponse, include_in_schema=False)
    @app.get("/ui", response_class=HTMLResponse, include_in_schema=False)
    async def serve_mcp_app() -> HTMLResponse:
        """Serve the interactive RailPilot MCP App presentation layer."""
        if app_dist_path.exists():
            return HTMLResponse(content=app_dist_path.read_text(encoding="utf-8"))
        return HTMLResponse(
            content=(
                "<!DOCTYPE html><html><body>"
                "<h3>RailPilot MCP App</h3>"
                "<p>Interactive booking UI resource ready.</p>"
                "</body></html>"
            )
        )

    # 6. Global Exception Handlers
    @app.exception_handler(AuthenticationError)
    async def auth_exception_handler(_: Request, exc: AuthenticationError) -> JSONResponse:
        logger.warning("Authentication failed: %s", exc.message)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "status": "error",
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            },
        )

    @app.exception_handler(AuthorizationError)
    async def forbidden_exception_handler(_: Request, exc: AuthorizationError) -> JSONResponse:
        logger.warning("Authorization denied: %s", exc.message)
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "status": "error",
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            },
        )

    @app.exception_handler(RateLimitExceededError)
    async def rate_limit_exception_handler(_: Request, exc: RateLimitExceededError) -> JSONResponse:
        retry_after = exc.details.get("retry_after_seconds", 60)
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(retry_after)},
            content={
                "status": "error",
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            },
        )

    @app.exception_handler(RailPilotError)
    async def railpilot_exception_handler(_: Request, exc: RailPilotError) -> JSONResponse:
        logger.warning(
            "Application error: %s (code: %s, details: %s)", exc.message, exc.code, exc.details
        )
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": exc.__class__.__name__,
                "message": exc.message,
                "code": exc.code,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        req_id = get_current_request_id()
        logger.error("Unhandled server exception [req:%s]: %s", req_id, exc, exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "InternalServerError",
                "message": "An internal server error occurred.",
            },
        )

    return app


# Default ASGI application instance
app = create_app()
