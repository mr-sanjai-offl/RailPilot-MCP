"""Health check and readiness verification endpoints."""

import time

from fastapi import APIRouter, Response, status

from railpilot.config import get_settings
from railpilot.database.session import get_db_manager
from railpilot.redis import get_redis_manager
from railpilot.schemas.status import DependencyStatus, HealthResponse, ReadinessResponse

router = APIRouter(tags=["Health & Diagnostics"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Liveness probe",
    description="Returns HTTP 200 if the RailPilot HTTP process is running.",
)
async def health_check() -> HealthResponse:
    """Return application liveness status."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service="railpilot",
        version=settings.APP_VERSION,
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
    description="Verifies operational readiness of backing services (PostgreSQL and Redis).",
)
async def readiness_check(response: Response) -> ReadinessResponse:
    """Verify PostgreSQL and Redis connectivity and return dependency diagnostics."""
    settings = get_settings()
    dependencies: dict[str, DependencyStatus] = {}
    all_ready = True

    # 1. PostgreSQL Check
    db_start = time.perf_counter()
    try:
        db_healthy = await get_db_manager().check_health()
        db_latency = (time.perf_counter() - db_start) * 1000
        if db_healthy:
            dependencies["database"] = DependencyStatus(
                status="healthy",
                latency_ms=round(db_latency, 2),
            )
        else:
            all_ready = False
            dependencies["database"] = DependencyStatus(
                status="unhealthy",
                latency_ms=round(db_latency, 2),
                details="Database ping returned unexpected response",
            )
    except Exception as exc:  # noqa: BLE001
        all_ready = False
        db_latency = (time.perf_counter() - db_start) * 1000
        dependencies["database"] = DependencyStatus(
            status="unhealthy",
            latency_ms=round(db_latency, 2),
            details=str(exc),
        )

    # 2. Redis Check
    try:
        redis_healthy, redis_latency, redis_err = await get_redis_manager().check_health()
        if redis_healthy:
            dependencies["redis"] = DependencyStatus(
                status="healthy",
                latency_ms=redis_latency,
            )
        else:
            all_ready = False
            dependencies["redis"] = DependencyStatus(
                status="unhealthy",
                latency_ms=redis_latency,
                details=redis_err,
            )
    except Exception as exc:  # noqa: BLE001
        all_ready = False
        dependencies["redis"] = DependencyStatus(
            status="unhealthy",
            details=str(exc),
        )

    if not all_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="not_ready",
            service="railpilot",
            version=settings.APP_VERSION,
            dependencies=dependencies,
        )

    return ReadinessResponse(
        status="ready",
        service="railpilot",
        version=settings.APP_VERSION,
        dependencies=dependencies,
    )
