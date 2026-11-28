"""MCP tools for booking workflow management and preparation."""

from datetime import date
from typing import Any

from railpilot.booking.service import BookingService
from railpilot.exceptions import ValidationError
from railpilot.server.tools.common import parse_uuid, safe_tool_execution


def register_booking_tools(server: Any, booking_service: BookingService) -> None:
    """Register booking workflow tools on FastMCP server."""

    @server.tool(
        name="get_booking_context",
        description=(
            "Return the current active booking context (route, selected train, passenger count, "
            "workflow state) without needing prior conversation history."
        ),
    )
    @safe_tool_execution
    async def get_booking_context(
        booking_id: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Fetch active booking context."""
        if not user_id:
            raise ValidationError("user_id parameter is required to retrieve booking context.")

        user_uuid = parse_uuid(user_id, field_name="user_id")
        booking_uuid = parse_uuid(booking_id, field_name="booking_id") if booking_id else None

        return await booking_service.get_booking_context(
            booking_id=booking_uuid,
            user_id=user_uuid,
        )

    @server.tool(
        name="select_train",
        description=(
            "Select a train for an active booking from search results. Updates the workflow state "
            "to TRAIN_SELECTED and calculates fare."
        ),
    )
    @safe_tool_execution
    async def select_train(
        booking_id: str,
        train_number: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Link a train number to the booking."""
        booking_uuid = parse_uuid(booking_id, field_name="booking_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")

        return await booking_service.select_train(
            booking_id=booking_uuid,
            train_number=train_number.strip(),
            user_id=user_uuid,
        )

    @server.tool(
        name="select_passengers",
        description=(
            "Assign passenger UUIDs to an active booking. Validates ownership and advances state to "
            "PASSENGERS_READY."
        ),
    )
    @safe_tool_execution
    async def select_passengers(
        booking_id: str,
        passenger_ids: list[str],
        user_id: str,
    ) -> dict[str, Any]:
        """Assign passengers to booking."""
        booking_uuid = parse_uuid(booking_id, field_name="booking_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")
        parsed_pids = [parse_uuid(pid, field_name="passenger_id") for pid in passenger_ids]

        return await booking_service.select_passengers(
            booking_id=booking_uuid,
            passenger_ids=parsed_pids,
            user_id=user_uuid,
        )

    @server.tool(
        name="prepare_booking",
        description=(
            "Validate whether all required details (route, date, train, availability, passengers) "
            "are complete for human review. If incomplete, lists missing fields. If complete, advances state to REVIEW."
        ),
    )
    @safe_tool_execution
    async def prepare_booking(
        booking_id: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Validate booking completeness for human handoff."""
        booking_uuid = parse_uuid(booking_id, field_name="booking_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")

        return await booking_service.prepare_booking(
            booking_id=booking_uuid,
            user_id=user_uuid,
        )

    @server.tool(
        name="save_booking",
        description="Idempotently persist or update a booking record and context.",
    )
    @safe_tool_execution
    async def save_booking(
        user_id: str,
        source: str,
        destination: str,
        journey_date: str,
        travel_class: str,
        quota: str = "GENERAL",
        train_number: str | None = None,
        train_name: str | None = None,
        passenger_ids: list[str] | None = None,
        booking_id: str | None = None,
    ) -> dict[str, Any]:
        """Persist or update booking details."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        booking_uuid = parse_uuid(booking_id, field_name="booking_id") if booking_id else None

        try:
            parsed_date = date.fromisoformat(journey_date.strip())
        except ValueError as exc:
            raise ValidationError(
                f"Invalid date format '{journey_date}'. Expected ISO format YYYY-MM-DD."
            ) from exc

        return await booking_service.save_booking(
            user_id=user_uuid,
            source=source,
            destination=destination,
            journey_date=parsed_date,
            travel_class=travel_class,
            quota=quota,
            train_number=train_number,
            train_name=train_name,
            passenger_ids=passenger_ids,
            booking_id=booking_uuid,
        )
