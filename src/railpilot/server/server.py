"""FastMCP server foundation for RailPilot."""

import logging
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

from railpilot.booking.service import BookingService
from railpilot.browser.service import BrowserHandoffService
from railpilot.config import Settings, get_settings
from railpilot.database.session import DatabaseManager, get_db_manager
from railpilot.memory.service import MemoryService
from railpilot.railway.base import RailwayProvider
from railpilot.railway.mock import MockRailwayProvider
from railpilot.scheduler.service import TatkalSchedulerService
from railpilot.server.tools.booking import register_booking_tools
from railpilot.server.tools.browser import register_browser_tools
from railpilot.server.tools.memory import register_memory_tools
from railpilot.server.tools.passengers import register_passenger_tools
from railpilot.server.tools.scheduler import register_scheduler_tools
from railpilot.server.tools.trains import register_train_tools
from railpilot.services.passenger import PassengerService
from railpilot.services.status import StatusService

logger = logging.getLogger(__name__)


def create_mcp_server(
    settings: Settings | None = None,
    db_manager: DatabaseManager | None = None,
    railway_provider: RailwayProvider | None = None,
    memory_service: MemoryService | None = None,
    scheduler_service: TatkalSchedulerService | None = None,
    browser_service: BrowserHandoffService | None = None,
) -> FastMCP:
    """Instantiate and configure the RailPilot FastMCP server with all domain tools."""
    app_settings = settings or get_settings()
    active_db = db_manager or get_db_manager()
    active_provider = railway_provider or MockRailwayProvider()

    passenger_service = PassengerService(active_db)
    booking_service = BookingService(
        db_manager=active_db,
        railway_provider=active_provider,
        passenger_service=passenger_service,
        settings=app_settings,
    )
    active_memory = memory_service or MemoryService(
        db_manager=active_db,
        settings=app_settings,
    )
    active_scheduler = scheduler_service or TatkalSchedulerService(
        db_manager=active_db,
        booking_service=booking_service,
        settings=app_settings,
    )
    active_browser = browser_service or BrowserHandoffService(
        db_manager=active_db,
        settings=app_settings,
    )

    server = FastMCP(
        name=app_settings.APP_NAME,
        instructions=(
            "RailPilot MCP Server: Production-grade conversational railway assistant. "
            "Supports train search, availability, passenger management, and booking workflow state."
        ),
    )

    # 1. Phase 01 Diagnostic Status Tool
    @server.tool(
        name="railpilot_status",
        description="Return compact diagnostic status of the RailPilot service and backing infrastructure.",
    )
    async def railpilot_status() -> dict[str, Any]:
        """Diagnostic tool returning service version, environment, and readiness status."""
        service = StatusService(app_settings)
        system_status = await service.get_system_status()
        return system_status.model_dump()

    # 2. Register Phase 02 Domain Tools
    register_train_tools(server, booking_service)
    register_passenger_tools(server, passenger_service)
    register_booking_tools(server, booking_service)

    # 3. Register Phase 04 Memory Tools
    register_memory_tools(server, active_memory)

    # 4. Register Phase 05 Scheduler Tools
    register_scheduler_tools(server, active_scheduler)

    # 5. Register Phase 06 Browser Session Handoff Tools
    register_browser_tools(server, active_browser)

    # 6. Register Phase 03 MCP App Presentation Resource
    app_dist_path = Path(__file__).resolve().parents[3] / "apps" / "mcp_app" / "dist" / "index.html"

    @server.resource(
        "ui://railpilot/app.html",
        name="RailPilot Booking UI",
        mime_type="text/html;profile=mcp-app",
        meta={"ui": {"prefersBorder": False}},
    )
    def railpilot_app_ui() -> str:
        """Return the compiled self-contained interactive RailPilot MCP App."""
        if app_dist_path.exists():
            return app_dist_path.read_text(encoding="utf-8")
        return (
            "<!DOCTYPE html><html><body>"
            "<h3>RailPilot MCP App</h3>"
            "<p>Interactive booking UI resource ready.</p>"
            "</body></html>"
        )

    return server


# Default server instance for MCP runner / CLI
mcp = create_mcp_server()
