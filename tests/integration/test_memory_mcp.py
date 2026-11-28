"""Integration tests for Memory MCP tools."""

import json
import uuid

import pytest

from railpilot.config import Settings
from railpilot.database.models import User
from railpilot.database.session import DatabaseManager
from railpilot.railway.mock import MockRailwayProvider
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
async def memory_mcp_server(test_settings: Settings, test_db_manager: DatabaseManager):
    """Provide a configured FastMCP server with MemoryService wired via create_mcp_server."""
    provider = MockRailwayProvider()
    return create_mcp_server(
        settings=test_settings,
        db_manager=test_db_manager,
        railway_provider=provider,
    )


@pytest.mark.asyncio
async def test_all_13_mcp_tools_registered(memory_mcp_server) -> None:
    """Verify that all 13 production FastMCP tools are registered on the server."""
    tools = await memory_mcp_server.list_tools()
    tool_names = [t.name for t in tools]

    expected_tools = [
        # Phase 01 Diagnostic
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
    ]

    for tool_name in expected_tools:
        assert tool_name in tool_names, f"Expected tool '{tool_name}' not registered in FastMCP"

    assert len(tool_names) == 13


@pytest.mark.asyncio
async def test_mcp_memory_lifecycle(memory_mcp_server, test_db_manager: DatabaseManager) -> None:
    """Test full MCP tool cycle: remember, get, retrieve, forget."""
    async with test_db_manager.session() as session:
        user = User(external_user_id=f"mcp_user_{uuid.uuid4()}", display_name="MCP Memory User")
        session.add(user)
        await session.commit()
        user_id = str(user.id)

    # 1. remember_preference tool
    res_rem = await memory_mcp_server.call_tool(
        "remember_preference",
        {
            "user_id": user_id,
            "key": "preferred_class",
            "value": "2A",
            "memory_type": "CLASS_PREFERENCE",
            "importance": "HIGH",
        },
    )
    data_rem = extract_content(res_rem)
    assert data_rem["status"] == "ok"
    assert data_rem["data"]["saved"] is True

    # 2. get_memories tool
    res_get = await memory_mcp_server.call_tool(
        "get_memories",
        {"user_id": user_id},
    )
    data_get = extract_content(res_get)
    assert data_get["status"] == "ok"
    assert len(data_get["memories"]) == 1
    assert data_get["memories"][0]["value"] == "2A"

    # 3. retrieve_memory tool
    res_ret = await memory_mcp_server.call_tool(
        "retrieve_memory",
        {"user_id": user_id, "query": "Which travel class do I prefer?"},
    )
    data_ret = extract_content(res_ret)
    assert data_ret["status"] == "ok"
    assert "User Travel Preferences:" in data_ret["context"]
    assert "preferred class" in data_ret["context"]

    # 4. forget_memory tool
    res_for = await memory_mcp_server.call_tool(
        "forget_memory",
        {"user_id": user_id, "key": "preferred_class"},
    )
    data_for = extract_content(res_for)
    assert data_for["status"] == "ok"
    assert data_for["data"]["forgotten"] is True

    # Verify memory list is now empty
    res_get_after = await memory_mcp_server.call_tool(
        "get_memories",
        {"user_id": user_id},
    )
    data_get_after = extract_content(res_get_after)
    assert len(data_get_after["memories"]) == 0


@pytest.mark.asyncio
async def test_mcp_memory_validation_error(memory_mcp_server) -> None:
    """Test that invalid inputs return safe error responses."""
    # Empty key
    res = await memory_mcp_server.call_tool(
        "remember_preference",
        {
            "user_id": str(uuid.uuid4()),
            "key": "",
            "value": "some_value",
        },
    )
    data = extract_content(res)
    assert data["status"] == "error"
    assert data["error"]["code"] == "VALIDATION_ERROR"
