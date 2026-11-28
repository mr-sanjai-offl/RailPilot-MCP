"""Main entrypoint for RailPilot FastAPI and MCP HTTP service."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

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
