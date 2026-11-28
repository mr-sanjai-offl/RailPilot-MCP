"""MCP tools for train search and availability."""

from datetime import date
from typing import Any

from railpilot.booking.service import BookingService
from railpilot.exceptions import ValidationError
from railpilot.schemas.enums import Quota, TravelClass
from railpilot.server.tools.common import safe_tool_execution


def register_train_tools(server: Any, booking_service: BookingService) -> None:
    """Register train search and availability tools on FastMCP server."""

    @server.tool(
        name="search_trains",
        description=(
            "Search for available trains between source and destination stations on a specific date. "
            "Returns a compact list of trains with numbers, names, departure/arrival times, and duration."
        ),
    )
    @safe_tool_execution
    async def search_trains(
        source: str,
        destination: str,
        journey_date: str,
        travel_class: str | None = None,
        quota: str | None = None,
    ) -> dict[str, Any]:
        """Search trains matching route and parameters."""
        try:
            parsed_date = date.fromisoformat(journey_date.strip())
        except ValueError as exc:
            raise ValidationError(
                f"Invalid date format '{journey_date}'. Expected ISO format YYYY-MM-DD.",
                details={"journey_date": journey_date},
            ) from exc

        parsed_class = TravelClass.from_str(travel_class) if travel_class else None
        parsed_quota = Quota.from_str(quota) if quota else None

        src_code, dst_code, trains = await booking_service.search_trains(
            source=source,
            destination=destination,
            journey_date=parsed_date,
            travel_class=parsed_class,
            quota=parsed_quota,
        )

        return {
            "status": "ok",
            "journey_date": str(parsed_date),
            "source": src_code,
            "destination": dst_code,
            "trains": [t.model_dump() for t in trains],
        }

    @server.tool(
        name="get_availability",
        description=(
            "Check seat availability and calculate ticket fare for a specific train, date, travel class, and quota."
        ),
    )
    @safe_tool_execution
    async def get_availability(
        train_number: str,
        journey_date: str,
        travel_class: str,
        quota: str = "GENERAL",
    ) -> dict[str, Any]:
        """Query seat availability and fare."""
        try:
            parsed_date = date.fromisoformat(journey_date.strip())
        except ValueError as exc:
            raise ValidationError(
                f"Invalid date format '{journey_date}'. Expected ISO format YYYY-MM-DD."
            ) from exc

        tc = TravelClass.from_str(travel_class)
        q = Quota.from_str(quota)

        avail = await booking_service.get_availability(
            train_number=train_number.strip(),
            journey_date=parsed_date,
            travel_class=tc,
            quota=q,
        )

        return {
            "status": "ok",
            "train_number": avail.train_number,
            "journey_date": str(avail.journey_date),
            "class": avail.travel_class.value,
            "quota": avail.quota.value,
            "availability": avail.status.value,
            "available_count": avail.available_count,
            "fare": avail.fare,
        }
