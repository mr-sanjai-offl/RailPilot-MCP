"""MCP tools for user preferences and conversational memory."""

from typing import Any

from railpilot.memory.service import MemoryService
from railpilot.server.tools.common import parse_uuid, safe_tool_execution


def register_memory_tools(server: Any, memory_service: MemoryService) -> None:
    """Register memory and preference management tools on FastMCP server."""

    @server.tool(
        name="remember_preference",
        description="Store or update a user preference (e.g. preferred station, class, or quota).",
    )
    @safe_tool_execution
    async def remember_preference(
        user_id: str,
        key: str,
        value: str,
        memory_type: str = "TRAVEL_PREFERENCE",
        importance: str = "MEDIUM",
        source: str = "USER_EXPLICIT",
    ) -> dict[str, Any]:
        """Record a persistent user preference with deterministic duplicate handling."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        await memory_service.remember_preference(
            user_id=user_uuid,
            key=key,
            value=value,
            memory_type=memory_type,
            importance=importance,
            source=source,
        )
        return {
            "status": "ok",
            "data": {
                "saved": True,
            },
        }

    @server.tool(
        name="get_memories",
        description="List active preferences and saved memories for a specific user.",
    )
    @safe_tool_execution
    async def get_memories(
        user_id: str,
        memory_type: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        """Return active memories strictly scoped to the requesting user."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        memories = await memory_service.get_memories(
            user_id=user_uuid,
            memory_type=memory_type,
            limit=limit,
        )
        return {
            "status": "ok",
            "memories": [
                {
                    "id": str(m.id),
                    "key": m.key,
                    "value": m.value,
                    "memory_type": m.memory_type,
                    "importance": m.importance_level,
                }
                for m in memories
            ],
        }

    @server.tool(
        name="retrieve_memory",
        description="Search and retrieve relevant user preferences for an intent or query.",
    )
    @safe_tool_execution
    async def retrieve_memory(
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> dict[str, Any]:
        """Retrieve token-efficient relevant memories matching query or intent."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        results = await memory_service.retrieve_memory(
            user_id=user_uuid,
            query=query,
            limit=limit,
        )
        context = await memory_service.build_memory_context(
            user_id=user_uuid,
            query=query,
            max_items=limit,
        )

        return {
            "status": "ok",
            "context": context.context_text,
            "results": [
                {
                    "key": r.memory.key,
                    "value": r.memory.value,
                    "relevance": r.relevance_score,
                    "match_type": r.match_type,
                }
                for r in results
            ],
        }

    @server.tool(
        name="forget_memory",
        description="Deactivate a saved user preference by memory ID or by key.",
    )
    @safe_tool_execution
    async def forget_memory(
        user_id: str,
        memory_id: str | None = None,
        key: str | None = None,
    ) -> dict[str, Any]:
        """Deactivate preference memory verifying user ownership."""
        user_uuid = parse_uuid(user_id, field_name="user_id")
        mem_uuid = parse_uuid(memory_id, field_name="memory_id") if memory_id else None
        deactivated = await memory_service.forget_memory(
            user_id=user_uuid,
            memory_id=mem_uuid,
            key=key,
        )
        return {
            "status": "ok",
            "data": {
                "forgotten": deactivated,
            },
        }
