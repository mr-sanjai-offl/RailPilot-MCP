"""Integration tests covering all Phase 02 FastMCP tools."""

import json
from datetime import date, timedelta

import pytest

from railpilot.config import Settings
from railpilot.database.session import DatabaseManager
from railpilot.railway.mock import MockRailwayProvider
from railpilot.server.server import create_mcp_server
from railpilot.services.passenger import PassengerService


@pytest.fixture
async def phase02_mcp(test_settings: Settings, test_db_manager: DatabaseManager):
    """Provide a configured FastMCP server backed by test DatabaseManager."""
    provider = MockRailwayProvider()
    return create_mcp_server(
        settings=test_settings,
        db_manager=test_db_manager,
        railway_provider=provider,
    )


def extract_content(tool_result) -> dict:
    """Helper to extract dictionary response from FastMCP CallToolResult."""
    if hasattr(tool_result, "structured_content") and tool_result.structured_content:
        return tool_result.structured_content
    for item in tool_result.content:
        if getattr(item, "type", None) == "text":
            return json.loads(item.text)
    raise ValueError(f"No text content in tool result: {tool_result}")


@pytest.mark.asyncio
async def test_mcp_search_trains(phase02_mcp) -> None:
    """Test search_trains MCP tool."""
    journey_date = str(date.today() + timedelta(days=10))
    res = await phase02_mcp.call_tool(
        "search_trains",
        {"source": "Erode", "destination": "Chennai", "journey_date": journey_date},
    )
    data = extract_content(res)
    assert data["status"] == "ok"
    assert data["source"] == "ED"
    assert data["destination"] == "MAS"
    assert len(data["trains"]) >= 3


@pytest.mark.asyncio
async def test_mcp_get_availability(phase02_mcp) -> None:
    """Test get_availability MCP tool."""
    journey_date = str(date.today() + timedelta(days=5))
    res = await phase02_mcp.call_tool(
        "get_availability",
        {
            "train_number": "12674",
            "journey_date": journey_date,
            "travel_class": "2A",
            "quota": "GENERAL",
        },
    )
    data = extract_content(res)
    assert data["status"] == "ok"
    assert data["train_number"] == "12674"
    assert data["availability"] == "AVAILABLE"
    assert data["fare"] == 1450.0


@pytest.mark.asyncio
async def test_mcp_end_to_end_flow(phase02_mcp, test_db_manager: DatabaseManager) -> None:
    """Test the complete Phase 02 conceptual flow:
    search_trains -> get_availability -> get_passengers -> save_booking ->
    select_train -> select_passengers -> prepare_booking -> get_booking_context.
    """
    # 1. Setup user and passengers in DB
    p_service = PassengerService(test_db_manager)
    user_id = await p_service.get_or_create_user("flow_user_ext", "Flow User")
    user_id_str = str(user_id)

    p1 = await p_service.add_passenger(user_id, "Aarav Sharma", 29, "M")
    p2 = await p_service.add_passenger(user_id, "Diya Sharma", 27, "F")

    journey_date = str(date.today() + timedelta(days=14))

    # 2. Search trains
    search_res = await phase02_mcp.call_tool(
        "search_trains",
        {"source": "ED", "destination": "MAS", "journey_date": journey_date},
    )
    search_data = extract_content(search_res)
    assert search_data["status"] == "ok"
    assert any(t["train_number"] == "12674" for t in search_data["trains"])

    # 3. Get availability
    avail_res = await phase02_mcp.call_tool(
        "get_availability",
        {
            "train_number": "12674",
            "journey_date": journey_date,
            "travel_class": "2A",
            "quota": "GENERAL",
        },
    )
    avail_data = extract_content(avail_res)
    assert avail_data["status"] == "ok"

    # 4. Get passengers
    pass_res = await phase02_mcp.call_tool("get_passengers", {"user_id": user_id_str})
    pass_data = extract_content(pass_res)
    assert pass_data["status"] == "ok"
    assert len(pass_data["passengers"]) == 2

    # 5. Save initial booking
    save_res = await phase02_mcp.call_tool(
        "save_booking",
        {
            "user_id": user_id_str,
            "source": "ED",
            "destination": "MAS",
            "journey_date": journey_date,
            "travel_class": "2A",
            "quota": "GENERAL",
        },
    )
    save_data = extract_content(save_res)
    assert save_data["status"] == "ok"
    booking_id = save_data["booking_id"]

    # 6. Select train
    sel_train_res = await phase02_mcp.call_tool(
        "select_train",
        {
            "booking_id": booking_id,
            "train_number": "12674",
            "user_id": user_id_str,
        },
    )
    sel_train_data = extract_content(sel_train_res)
    assert sel_train_data["status"] == "ok"
    assert sel_train_data["state"] == "TRAIN_SELECTED"

    # 7. Select passengers
    sel_pass_res = await phase02_mcp.call_tool(
        "select_passengers",
        {
            "booking_id": booking_id,
            "passenger_ids": [str(p1.id), str(p2.id)],
            "user_id": user_id_str,
        },
    )
    sel_pass_data = extract_content(sel_pass_res)
    assert sel_pass_data["status"] == "ok"
    assert sel_pass_data["state"] == "PASSENGERS_READY"

    # 8. Prepare booking
    prep_res = await phase02_mcp.call_tool(
        "prepare_booking",
        {"booking_id": booking_id, "user_id": user_id_str},
    )
    prep_data = extract_content(prep_res)
    assert prep_data["status"] == "ready_for_review"
    assert prep_data["state"] == "REVIEW"

    # 9. Get booking context
    ctx_res = await phase02_mcp.call_tool(
        "get_booking_context",
        {"booking_id": booking_id, "user_id": user_id_str},
    )
    ctx_data = extract_content(ctx_res)
    assert ctx_data["status"] == "ok"
    assert ctx_data["booking_id"] == booking_id
    assert ctx_data["state"] == "REVIEW"
    assert ctx_data["train"]["number"] == "12674"
    assert ctx_data["passenger_count"] == 2


@pytest.mark.asyncio
async def test_mcp_error_responses(phase02_mcp) -> None:
    """Test error handling contracts for invalid requests."""
    # Invalid station
    res1 = await phase02_mcp.call_tool(
        "search_trains",
        {"source": "Atlantis", "destination": "Chennai", "journey_date": "2026-12-01"},
    )
    data1 = extract_content(res1)
    assert data1["status"] == "error"
    assert data1["error"]["code"] == "STATION_NOT_FOUND"

    # Invalid date format
    res2 = await phase02_mcp.call_tool(
        "search_trains",
        {"source": "ED", "destination": "MAS", "journey_date": "invalid-date"},
    )
    data2 = extract_content(res2)
    assert data2["status"] == "error"
    assert data2["error"]["code"] == "VALIDATION_ERROR"
