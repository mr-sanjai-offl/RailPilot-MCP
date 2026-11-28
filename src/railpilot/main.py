"""Main entrypoint for RailPilot FastAPI and MCP HTTP service."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import HTMLResponse, JSONResponse

from railpilot.config import Settings, get_settings
from railpilot.database.session import get_db_manager
from railpilot.exceptions import RailPilotError
from railpilot.health import router as health_router
from railpilot.logging import get_logger, setup_logging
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

    # Health & Diagnostics Endpoints
    app.include_router(health_router)

    # MCP App Web UI Endpoint (Phase 03)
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

    # Global Exception Handlers
    @app.exception_handler(RailPilotError)
    async def railpilot_exception_handler(_: Request, exc: RailPilotError) -> JSONResponse:
        logger.warning("Application error: %s (details: %s)", exc.message, exc.details)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": exc.__class__.__name__,
                "message": exc.message,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled server exception: %s", exc, exc_info=True)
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
