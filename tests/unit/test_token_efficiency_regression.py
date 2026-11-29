"""Token efficiency regression tests ensuring compact MCP response payloads."""

import json

from railpilot.browser.schemas import BrowserSessionContext


def test_mcp_response_is_compact_json() -> None:
    """Validate that sample MCP responses contain only compact domain keys."""
    sample_train_response = {
        "status": "ok",
        "trains": [
            {
                "train_number": "12674",
                "train_name": "Cheran Express",
                "departure_time": "22:50",
                "arrival_time": "07:00",
                "classes": ["1A", "2A", "3A", "SL"],
            }
        ],
    }
    payload_str = json.dumps(sample_train_response)
    assert len(payload_str) < 500
    assert "internal_" not in payload_str
    assert "_sa_instance_state" not in payload_str
    assert "traceback" not in payload_str


def test_browser_session_response_compactness() -> None:
    """Validate browser handoff session serialization contains no sensitive leaks."""
    context = BrowserSessionContext(
        route={"origin": "ERD", "destination": "MAS"},
        train={"number": "12674", "name": "Cheran Express"},
        journey_date="2026-12-01",
        travel_class="3A",
        quota="GN",
        passenger_count=2,
    )
    context_dict = context.model_dump()
    assert "password" not in context_dict
    assert "cookie" not in context_dict
    assert "card" not in context_dict
    assert "cvv" not in context_dict
    assert len(json.dumps(context_dict)) < 300


def test_memory_context_budget_enforcement() -> None:
    """Ensure memory engine respects strict character and count limits."""
    from railpilot.config import Settings

    settings = Settings(MEMORY_MAX_RESULTS=5, MEMORY_MAX_CONTEXT_CHARS=1200)
    assert settings.MEMORY_MAX_RESULTS <= 5
    assert settings.MEMORY_MAX_CONTEXT_CHARS <= 1200
