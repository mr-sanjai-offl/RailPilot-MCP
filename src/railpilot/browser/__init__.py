"""Browser session handoff and human-in-the-loop authorization module."""

from railpilot.browser.enums import BrowserHandoffResult, BrowserSessionStatus
from railpilot.browser.handoff import create_browser_handoff_context
from railpilot.browser.providers import (
    BrowserProvider,
    HumanBrowserProvider,
    MockBrowserProvider,
)
from railpilot.browser.repository import BrowserSessionRepository
from railpilot.browser.schemas import (
    BrowserHandoff,
    BrowserSessionContext,
    BrowserSessionListResponse,
    BrowserSessionRead,
    BrowserSessionResponse,
    BrowserSessionStatusRead,
)
from railpilot.browser.security import (
    generate_handoff_token,
    hash_handoff_token,
    verify_handoff_token,
)
from railpilot.browser.service import BrowserHandoffService
from railpilot.browser.session import (
    ALLOWED_SESSION_TRANSITIONS,
    CLOSABLE_SESSION_STATES,
    TERMINAL_SESSION_STATES,
    BrowserSessionStateMachine,
)

__all__ = [
    "ALLOWED_SESSION_TRANSITIONS",
    "CLOSABLE_SESSION_STATES",
    "TERMINAL_SESSION_STATES",
    "BrowserHandoff",
    "BrowserHandoffResult",
    "BrowserHandoffService",
    "BrowserProvider",
    "BrowserSessionContext",
    "BrowserSessionListResponse",
    "BrowserSessionRead",
    "BrowserSessionRepository",
    "BrowserSessionResponse",
    "BrowserSessionStateMachine",
    "BrowserSessionStatus",
    "BrowserSessionStatusRead",
    "HumanBrowserProvider",
    "MockBrowserProvider",
    "create_browser_handoff_context",
    "generate_handoff_token",
    "hash_handoff_token",
    "verify_handoff_token",
]
