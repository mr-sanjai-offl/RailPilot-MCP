"""Status application service supporting diagnostics and MCP status tool."""

from typing import Literal

from railpilot.config import Settings, get_settings
from railpilot.database.session import get_db_manager
from railpilot.redis import get_redis_manager
from railpilot.schemas.status import SystemStatus


class StatusService:
    """Service to evaluate system health and diagnostic state."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    async def get_system_status(self) -> SystemStatus:
        """Evaluate overall system readiness across database and redis dependencies."""
        db_healthy = False
        redis_healthy = False

        try:
            db_manager = get_db_manager()
            db_manager.initialize()
            db_healthy = await db_manager.check_health()
        except Exception:  # noqa: BLE001
            db_healthy = False

        try:
            redis_manager = get_redis_manager()
            redis_manager.initialize()
            redis_healthy, _, _ = await redis_manager.check_health()
        except Exception:  # noqa: BLE001
            redis_healthy = False

        status: Literal["ready", "degraded", "not_ready"]
        if db_healthy and redis_healthy:
            status = "ready"
        elif db_healthy or redis_healthy:
            status = "degraded"
        else:
            status = "not_ready"

        return SystemStatus(
            service="railpilot",
            version=self.settings.APP_VERSION,
            environment=self.settings.APP_ENV,
            status=status,
        )
