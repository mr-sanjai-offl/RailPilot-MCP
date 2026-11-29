"""FastMCP tools for browser handoff session management and human-in-the-loop authorization."""

from typing import Any

from railpilot.browser.service import BrowserHandoffService
from railpilot.exceptions import ValidationError
from railpilot.server.tools.common import parse_uuid, safe_tool_execution


def register_browser_tools(server: Any, browser_service: BrowserHandoffService) -> None:
    """Register browser session handoff tools on the FastMCP server."""

    @server.tool(
        name="create_browser_handoff",
        description=(
            "Generate a secure short-lived browser handoff session for an eligible booking. "
            "Delivers a one-time handoff token allowing the human user to open the session "
            "on the railway website. RailPilot never automates login, CAPTCHA, or payment."
        ),
    )
    @safe_tool_execution
    async def create_browser_handoff(
        booking_id: str,
        user_id: str | None = None,
        scheduled_job_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a browser handoff session for an eligible booking or Tatkal job."""
        booking_uuid = parse_uuid(booking_id, field_name="booking_id")
        job_uuid = (
            parse_uuid(scheduled_job_id, field_name="scheduled_job_id")
            if scheduled_job_id
            else None
        )

        if not user_id:
            async with browser_service.db.session() as session:
                from railpilot.database.repositories.booking import BookingRepository

                b_repo = BookingRepository(session)
                b = await b_repo.get_by_id(booking_uuid)
                if not b:
                    raise ValidationError(f"Booking {booking_id} not found.")
                user_uuid = b.user_id
        else:
            user_uuid = parse_uuid(user_id, field_name="user_id")

        return await browser_service.create_browser_handoff(
            booking_id=booking_uuid,
            user_id=user_uuid,
            scheduled_job_id=job_uuid,
        )

    @server.tool(
        name="get_browser_session",
        description=(
            "Retrieve current browser handoff session status with user ownership validation. "
            "Returns compact status and required human action without re-exposing tokens."
        ),
    )
    @safe_tool_execution
    async def get_browser_session(
        session_id: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Fetch status and required human action for a specific browser session."""
        session_uuid = parse_uuid(session_id, field_name="session_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")

        return await browser_service.get_browser_session(
            session_id=session_uuid,
            user_id=user_uuid,
        )

    @server.tool(
        name="list_browser_sessions",
        description="List active or past browser handoff sessions owned by the authenticated user.",
    )
    @safe_tool_execution
    async def list_browser_sessions(
        user_id: str,
        status: str | None = None,
        booking_id: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """List browser sessions strictly scoped to the requesting user."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        booking_uuid = parse_uuid(booking_id, field_name="booking_id") if booking_id else None

        return await browser_service.list_browser_sessions(
            user_id=user_uuid,
            status=status,
            booking_id=booking_uuid,
            limit=limit,
        )

    @server.tool(
        name="close_browser_session",
        description="Close an active browser handoff session and release associated resources.",
    )
    @safe_tool_execution
    async def close_browser_session(
        session_id: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Close an active or action-required browser handoff session."""
        session_uuid = parse_uuid(session_id, field_name="session_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")

        return await browser_service.close_browser_session(
            session_id=session_uuid,
            user_id=user_uuid,
        )

    @server.tool(
        name="complete_browser_handoff",
        description=(
            "Record a human-controlled completion signal for a browser session. "
            "Does NOT book a railway ticket or perform payments; records final user outcome "
            "and updates the local booking workflow state."
        ),
    )
    @safe_tool_execution
    async def complete_browser_handoff(
        session_id: str,
        user_id: str,
        result: str = "BOOKING_SUBMITTED",
    ) -> dict[str, Any]:
        """Record human user completion outcome for a browser handoff session."""
        session_uuid = parse_uuid(session_id, field_name="session_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")

        return await browser_service.complete_browser_handoff(
            session_id=session_uuid,
            user_id=user_uuid,
            result=result,
        )
