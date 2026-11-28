"""MCP tools for passenger management."""

from typing import Any

from railpilot.server.tools.common import parse_uuid, safe_tool_execution
from railpilot.services.passenger import PassengerService


def register_passenger_tools(server: Any, passenger_service: PassengerService) -> None:
    """Register passenger retrieval tools on FastMCP server."""

    @server.tool(
        name="get_passengers",
        description="Retrieve the current user's saved passenger list for selection.",
    )
    @safe_tool_execution
    async def get_passengers(user_id: str) -> dict[str, Any]:
        """Fetch saved passengers scoped strictly to user_id."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        passengers = await passenger_service.get_passengers_for_user(user_uuid)

        return {
            "status": "ok",
            "passengers": [
                {
                    "id": str(p.id),
                    "name": p.name,
                    "age": p.age,
                    "gender": p.gender,
                }
                for p in passengers
            ],
        }
