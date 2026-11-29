"""MCP tools package."""

from railpilot.server.tools.booking import register_booking_tools
from railpilot.server.tools.browser import register_browser_tools
from railpilot.server.tools.memory import register_memory_tools
from railpilot.server.tools.passengers import register_passenger_tools
from railpilot.server.tools.scheduler import register_scheduler_tools
from railpilot.server.tools.trains import register_train_tools

__all__ = [
    "register_booking_tools",
    "register_browser_tools",
    "register_memory_tools",
    "register_passenger_tools",
    "register_scheduler_tools",
    "register_train_tools",
]
