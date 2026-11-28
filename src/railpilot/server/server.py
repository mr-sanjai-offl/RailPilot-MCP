"""FastMCP server foundation for RailPilot."""

import logging
from typing import Any

from fastmcp import FastMCP

from railpilot.config import Settings, get_settings
from railpilot.services.status import StatusService

logger = logging.getLogger(__name__)


def create_mcp_server(settings: Settings | None = None) -> FastMCP:
    """Instantiate and configure the RailPilot FastMCP server."""
    app_settings = settings or get_settings()

    server = FastMCP(
        name=app_settings.APP_NAME,
        instructions="RailPilot MCP Server: Production-grade conversational railway assistant foundation.",
    )

    @server.tool(
        name="railpilot_status",
        description="Return compact diagnostic status of the RailPilot service and environment.",
    )
    async def railpilot_status() -> dict[str, Any]:
        """Diagnostic tool returning service version, environment, and readiness status."""
        service = StatusService(app_settings)
        system_status = await service.get_system_status()
        return system_status.model_dump()

    return server


# Default server instance for MCP runner / CLI
mcp = create_mcp_server()
