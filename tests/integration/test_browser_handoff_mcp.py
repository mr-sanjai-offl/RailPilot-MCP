"""Integration tests covering all 5 FastMCP Browser Session Handoff tools and 22 total tool registry."""

import json
import uuid
from datetime import date, timedelta

import pytest

from railpilot.browser.enums import BrowserSessionStatus
from railpilot.config import Settings
from railpilot.database.models import Booking, User
from railpilot.database.session import DatabaseManager
from railpilot.railway.mock import MockRailwayProvider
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
async def browser_mcp_server(test_settings: Settings, test_db_manager: DatabaseManager):
    """Provide a configured FastMCP server with BrowserHandoffService wired."""
    provider = MockRailwayProvider()
    return create_mcp_server(
        settings=test_settings,
        db_manager=test_db_manager,
        railway_provider=provider,
    )


@pytest.mark.asyncio
async def test_all_22_mcp_tools_registered(browser_mcp_server) -> None:
    """Verify that all 22 production FastMCP tools are registered on the server."""
    tools = await browser_mcp_server.list_tools()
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
        # Phase 06 Browser Session Handoff (5 tools)
        "create_browser_handoff",
        "get_browser_session",
        "list_browser_sessions",
        "close_browser_session",
        "complete_browser_handoff",
    ]

    for tool_name in expected_tools:
        assert tool_name in tool_names, f"Expected tool '{tool_name}' not registered in FastMCP"

    assert len(tool_names) == 22, (
        f"Expected exactly 22 MCP tools, got {len(tool_names)}: {tool_names}"
    )


@pytest.mark.asyncio
async def test_mcp_browser_session_lifecycle(
    browser_mcp_server, test_db_manager: DatabaseManager
) -> None:
    """Verify end-to-end MCP create -> get -> list -> complete flow."""
    async with test_db_manager.session() as db:
        user = User(external_user_id=f"mcp_browser_{uuid.uuid4()}", display_name="MCP Browser User")
        db.add(user)
        await db.flush()

        booking = Booking(
            user_id=user.id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=5),
            travel_class="3A",
            quota="GN",
            workflow_state=BookingWorkflowState.REVIEW.value,
            train_number="12674",
            train_name="Cheran Express",
            passenger_ids=["p-123"],
        )
        db.add(booking)
        await db.commit()
        await db.refresh(user)
        await db.refresh(booking)
        user_id = str(user.id)
        booking_id = str(booking.id)

    # 1. create_browser_handoff
    create_res = await browser_mcp_server.call_tool(
        "create_browser_handoff",
        {"booking_id": booking_id, "user_id": user_id},
    )
    create_envelope = extract_content(create_res)
    assert create_envelope["status"] == "ok"
    create_data = create_envelope["data"]
    assert create_data["session_id"] is not None
    assert create_data["booking_id"] == booking_id
    assert create_data["status"] in (
        BrowserSessionStatus.READY.value,
        BrowserSessionStatus.USER_ACTION_REQUIRED.value,
    )
    session_id = create_data["session_id"]

    # 2. get_browser_session
    get_res = await browser_mcp_server.call_tool(
        "get_browser_session",
        {"session_id": session_id, "user_id": user_id},
    )
    get_envelope = extract_content(get_res)
    assert get_envelope["status"] == "ok"
    get_data = get_envelope["data"]
    assert get_data["session_id"] == session_id
    assert get_data["booking_id"] == booking_id
    assert get_data["status"] in (
        BrowserSessionStatus.READY.value,
        BrowserSessionStatus.USER_ACTION_REQUIRED.value,
    )

    # 3. list_browser_sessions
    list_res = await browser_mcp_server.call_tool(
        "list_browser_sessions",
        {"user_id": user_id},
    )
    list_envelope = extract_content(list_res)
    assert list_envelope["status"] == "ok"
    assert list_envelope["count"] >= 1
    assert any(s["session_id"] == session_id for s in list_envelope["sessions"])

    # 4. complete_browser_handoff
    complete_res = await browser_mcp_server.call_tool(
        "complete_browser_handoff",
        {"session_id": session_id, "user_id": user_id, "result": "BOOKING_SUBMITTED"},
    )
    complete_envelope = extract_content(complete_res)
    assert complete_envelope["status"] == "ok"
    complete_data = complete_envelope["data"]
    assert complete_data["session_id"] == session_id
    assert complete_data["status"] == BrowserSessionStatus.COMPLETED.value
    assert complete_data["result"] == "BOOKING_SUBMITTED"


@pytest.mark.asyncio
async def test_mcp_browser_session_user_isolation(
    browser_mcp_server, test_db_manager: DatabaseManager
) -> None:
    """Verify MCP tools reject access across distinct users."""
    async with test_db_manager.session() as db:
        user_a = User(external_user_id=f"mcp_user_a_{uuid.uuid4()}", display_name="User A")
        user_b = User(external_user_id=f"mcp_user_b_{uuid.uuid4()}", display_name="User B")
        db.add_all([user_a, user_b])
        await db.flush()

        booking_a = Booking(
            user_id=user_a.id,
            source="ED",
            destination="MAS",
            journey_date=date.today() + timedelta(days=5),
            travel_class="3A",
            quota="GN",
            train_number="12674",
            train_name="Cheran Express",
            passenger_ids=["p-123"],
            workflow_state=BookingWorkflowState.REVIEW.value,
        )
        db.add(booking_a)
        await db.commit()
        await db.refresh(user_a)
        await db.refresh(user_b)
        await db.refresh(booking_a)
        user_a_id = str(user_a.id)
        user_b_id = str(user_b.id)
        booking_a_id = str(booking_a.id)

    # User A creates a browser handoff session
    create_res = await browser_mcp_server.call_tool(
        "create_browser_handoff",
        {"booking_id": booking_a_id, "user_id": user_a_id},
    )
    create_envelope = extract_content(create_res)
    assert create_envelope["status"] == "ok"
    session_id = create_envelope["data"]["session_id"]

    # User B attempts to access User A's session -> must return error
    get_res = await browser_mcp_server.call_tool(
        "get_browser_session",
        {"session_id": session_id, "user_id": user_b_id},
    )
    get_data = extract_content(get_res)
    assert "error" in get_data or get_data.get("status") == "error"

    # User B attempts to close User A's session -> must return error
    close_res = await browser_mcp_server.call_tool(
        "close_browser_session",
        {"session_id": session_id, "user_id": user_b_id},
    )
    close_data = extract_content(close_res)
    assert "error" in close_data or close_data.get("status") == "error"
