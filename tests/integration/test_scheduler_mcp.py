"""Integration tests covering all 4 FastMCP Tatkal Scheduler tools and total tool counts."""

import json
import uuid
from datetime import date, timedelta

import pytest

from railpilot.config import Settings
from railpilot.database.models import User
from railpilot.database.models.booking import Booking
from railpilot.database.session import DatabaseManager
from railpilot.railway.mock import MockRailwayProvider
from railpilot.scheduler.enums import JobStatus
from railpilot.schemas.enums import BookingWorkflowState
from railpilot.server.server import create_mcp_server


def extract_content(tool_result) -> dict:
    """Helper to extract dictionary response from FastMCP CallToolResult."""
    if hasattr(tool_result, "structured_content") and tool_result.structured_content:
        return tool_result.structured_content
    for item in tool_result.content:
        if getattr(item, "type", None) == "text":
            return json.loads(item.text)
    raise ValueError(f"No text content in tool result: {tool_result}")


@pytest.fixture
async def scheduler_mcp_server(test_settings: Settings, test_db_manager: DatabaseManager):
    """Provide a configured FastMCP server with TatkalSchedulerService wired."""
    provider = MockRailwayProvider()
    return create_mcp_server(
        settings=test_settings,
        db_manager=test_db_manager,
        railway_provider=provider,
    )


@pytest.mark.asyncio
async def test_all_17_mcp_tools_registered(scheduler_mcp_server) -> None:
    """Verify that all 17 production FastMCP tools are registered on the server."""
    tools = await scheduler_mcp_server.list_tools()
    tool_names = [t.name for t in tools]

    expected_tools = [
        # Phase 01 Diagnostic (1 tool)
        "railpilot_status",
        # Phase 02 Booking Domain (8 tools)
        "search_trains",
        "get_availability",
        "get_passengers",
        "get_booking_context",
        "select_train",
        "select_passengers",
        "prepare_booking",
        "save_booking",
        # Phase 04 Memory Layer (4 tools)
        "remember_preference",
        "get_memories",
        "retrieve_memory",
        "forget_memory",
        # Phase 05 Tatkal Scheduler (4 tools)
        "schedule_tatkal_booking",
        "get_scheduled_jobs",
        "get_scheduled_job",
        "cancel_scheduled_job",
    ]

    for tool_name in expected_tools:
        assert tool_name in tool_names, f"Expected tool '{tool_name}' not registered in FastMCP"

    assert len(tool_names) >= 17, (
        f"Expected at least 17 MCP tools, got {len(tool_names)}: {tool_names}"
    )


@pytest.mark.asyncio
async def test_mcp_scheduler_lifecycle(
    scheduler_mcp_server, test_db_manager: DatabaseManager
) -> None:
    """Verify MCP schedule -> get list -> get single -> cancel lifecycle."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"mcp_sched_{uuid.uuid4()}", display_name="MCP Sched User")
        session.add(user)
        await session.flush()

        booking = Booking(
            user_id=user.id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=7),
            train_number="12674",
            travel_class="3A",
            quota="TATKAL",
            passenger_ids=[str(uuid.uuid4())],
            workflow_state=BookingWorkflowState.PASSENGERS_READY,
        )
        session.add(booking)
        await session.commit()
        user_id = str(user.id)
        booking_id = str(booking.id)

    # 1. schedule_tatkal_booking
    res_sched = await scheduler_mcp_server.call_tool(
        "schedule_tatkal_booking",
        {"booking_id": booking_id, "user_id": user_id},
    )
    sched_data = extract_content(res_sched)
    assert sched_data["status"] == "ok"
    job_id = sched_data["data"]["job_id"]
    assert sched_data["data"]["status"] == JobStatus.SCHEDULED.value

    # 2. get_scheduled_jobs (list)
    res_list = await scheduler_mcp_server.call_tool(
        "get_scheduled_jobs",
        {"user_id": user_id},
    )
    list_data = extract_content(res_list)
    assert list_data["status"] == "ok"
    assert any(j["job_id"] == job_id for j in list_data["jobs"])

    # 3. get_scheduled_job (single)
    res_get = await scheduler_mcp_server.call_tool(
        "get_scheduled_job",
        {"job_id": job_id, "user_id": user_id},
    )
    get_data = extract_content(res_get)
    assert get_data["status"] == "ok"
    assert get_data["job"]["job_id"] == job_id

    # 4. cancel_scheduled_job
    res_cancel = await scheduler_mcp_server.call_tool(
        "cancel_scheduled_job",
        {"job_id": job_id, "user_id": user_id},
    )
    cancel_data = extract_content(res_cancel)
    assert cancel_data["status"] == "ok"
    assert cancel_data["data"]["cancelled"] is True


@pytest.mark.asyncio
async def test_mcp_scheduler_user_isolation(
    scheduler_mcp_server, test_db_manager: DatabaseManager
) -> None:
    """Verify cross-user access via MCP tools is rejected."""
    async with test_db_manager.session() as session:
        user_a = User(external_user_id=f"user_a_{uuid.uuid4()}", display_name="User A")
        user_b = User(external_user_id=f"user_b_{uuid.uuid4()}", display_name="User B")
        session.add_all([user_a, user_b])
        await session.flush()

        booking = Booking(
            user_id=user_a.id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=7),
            train_number="12674",
            travel_class="3A",
            quota="TATKAL",
            passenger_ids=[str(uuid.uuid4())],
            workflow_state=BookingWorkflowState.PASSENGERS_READY,
        )
        session.add(booking)
        await session.commit()
        user_a_id = str(user_a.id)
        user_b_id = str(user_b.id)
        booking_id = str(booking.id)

    # User A schedules job
    res_sched = await scheduler_mcp_server.call_tool(
        "schedule_tatkal_booking",
        {"booking_id": booking_id, "user_id": user_a_id},
    )
    job_id = extract_content(res_sched)["data"]["job_id"]

    # User B attempts to access User A's job -> error
    res_b = await scheduler_mcp_server.call_tool(
        "get_scheduled_job",
        {"job_id": job_id, "user_id": user_b_id},
    )
    b_data = extract_content(res_b)
    assert b_data["status"] == "error"
    assert "UNAUTHORIZED" in b_data["error"]["code"] or "FORBIDDEN" in b_data["error"]["code"]
