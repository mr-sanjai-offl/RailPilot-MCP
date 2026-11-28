"""MCP tools for Tatkal scheduling and automated preparation management."""

from typing import Any

from railpilot.exceptions import ValidationError
from railpilot.scheduler.service import TatkalSchedulerService
from railpilot.server.tools.common import parse_uuid, safe_tool_execution


def register_scheduler_tools(server: Any, scheduler_service: TatkalSchedulerService) -> None:
    """Register Tatkal scheduling tools on the FastMCP server."""

    @server.tool(
        name="schedule_tatkal_booking",
        description=(
            "Schedule a booking for automatic Tatkal preparation ahead of opening time. "
            "Deterministic server-side logic calculates opening (10:00 AM IST for AC, 11:00 AM IST for Non-AC). "
            "At opening, booking is prepared for human-in-the-loop authorization."
        ),
    )
    @safe_tool_execution
    async def schedule_tatkal_booking(
        booking_id: str,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Schedule a Tatkal booking for automated preparation at opening time."""
        booking_uuid = parse_uuid(booking_id, field_name="booking_id")

        # If user_id is not explicitly passed in tool call, lookup booking's user_id
        if not user_id:
            async with scheduler_service.db.session() as session:
                from railpilot.database.repositories.booking import BookingRepository

                b_repo = BookingRepository(session)
                b = await b_repo.get_by_id(booking_uuid)
                if not b:
                    raise ValidationError(f"Booking {booking_id} not found.")
                user_uuid = b.user_id
        else:
            user_uuid = parse_uuid(user_id, field_name="user_id")

        return await scheduler_service.schedule_tatkal_booking(
            booking_id=booking_uuid,
            user_id=user_uuid,
        )

    @server.tool(
        name="get_scheduled_jobs",
        description="List active or filtered Tatkal scheduled jobs for the authenticated user.",
    )
    @safe_tool_execution
    async def get_scheduled_jobs(
        user_id: str,
        status: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Fetch scheduled jobs strictly scoped to the requesting user."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        jobs = await scheduler_service.get_scheduled_jobs(
            user_id=user_uuid,
            status=status,
            limit=limit,
        )
        return {
            "status": "ok",
            "jobs": [
                {
                    "job_id": str(j.id),
                    "booking_id": str(j.booking_id) if j.booking_id else None,
                    "status": j.status.value,
                    "scheduled_for": j.scheduled_for.isoformat(),
                    "class": j.tatkal_class,
                    "quota": j.tatkal_quota,
                    "route_summary": j.route_summary,
                    "started_at": j.started_at.isoformat() if j.started_at else None,
                    "completed_at": j.completed_at.isoformat() if j.completed_at else None,
                    "error_code": j.error_code,
                    "error_message": j.error_message,
                }
                for j in jobs
            ],
            "count": len(jobs),
        }

    @server.tool(
        name="get_scheduled_job",
        description="Fetch details of a specific Tatkal scheduled job verifying ownership.",
    )
    @safe_tool_execution
    async def get_scheduled_job(
        job_id: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Fetch a specific scheduled job with user isolation."""
        job_uuid = parse_uuid(job_id, field_name="job_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")
        job = await scheduler_service.get_scheduled_job(
            job_id=job_uuid,
            user_id=user_uuid,
        )
        return {
            "status": "ok",
            "job": {
                "job_id": str(job.id),
                "booking_id": str(job.booking_id) if job.booking_id else None,
                "status": job.status.value,
                "scheduled_for": job.scheduled_for.isoformat(),
                "class": job.tatkal_class,
                "quota": job.tatkal_quota,
                "route_summary": job.route_summary,
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                "error_code": job.error_code,
                "error_message": job.error_message,
            },
        }

    @server.tool(
        name="cancel_scheduled_job",
        description="Cancel an active Tatkal scheduled job prior to execution.",
    )
    @safe_tool_execution
    async def cancel_scheduled_job(
        job_id: str,
        user_id: str,
    ) -> dict[str, Any]:
        """Cancel an active scheduled job verifying cancellability and ownership."""
        job_uuid = parse_uuid(job_id, field_name="job_id")
        user_uuid = parse_uuid(user_id, field_name="user_id")
        return await scheduler_service.cancel_scheduled_job(
            job_id=job_uuid,
            user_id=user_uuid,
        )
