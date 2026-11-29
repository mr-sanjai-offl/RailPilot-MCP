"""Pydantic schemas for browser handoff sessions and client payloads."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from railpilot.browser.enums import BrowserSessionStatus
from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class BrowserHandoff(RailPilotBaseSchema):
    """Secure, short-lived handoff token package delivered once upon session creation."""

    type: str = Field(default="browser_session", description="Type identifier for client routing")
    token: str = Field(description="One-time raw handoff token for client browser authentication")
    expires_at: datetime = Field(description="Handoff token expiration timestamp")


class BrowserSessionContext(RailPilotBaseSchema):
    """Privacy-preserving minimal context passed to client browser layer."""

    route: dict[str, str] = Field(description="Origin and destination stations")
    journey_date: str = Field(description="Date of journey in YYYY-MM-DD")
    train: dict[str, str] = Field(description="Train number and name")
    travel_class: str = Field(description="Railway travel class (e.g. 3A, 2A, SL)")
    quota: str = Field(description="Booking quota (e.g. GENERAL, TATKAL)")
    passenger_count: int = Field(description="Count of passengers to be booked")


class BrowserSessionRead(IdentifiableSchema, TimestampedSchema):
    """Full representation of a persisted browser handoff session (token hash redacted)."""

    user_id: uuid.UUID
    booking_id: uuid.UUID
    scheduled_job_id: uuid.UUID | None = None
    provider: str = Field(default="mock")
    status: BrowserSessionStatus = Field(default=BrowserSessionStatus.CREATED)
    handoff_expires_at: datetime = Field(description="Session expiration timestamp")
    opened_at: datetime | None = None
    completed_at: datetime | None = None
    closed_at: datetime | None = None
    last_activity_at: datetime | None = None
    failure_code: str | None = None
    failure_message: str | None = None
    metadata_json: dict[str, Any] | None = None


class BrowserSessionResponse(RailPilotBaseSchema):
    """Structured response for newly created or active browser handoff session."""

    session_id: str
    booking_id: str
    status: BrowserSessionStatus
    expires_at: datetime
    handoff: BrowserHandoff | None = None
    message: str | None = None


class BrowserSessionStatusRead(RailPilotBaseSchema):
    """Compact status report for polling or UI updates without sensitive details."""

    session_id: str
    status: BrowserSessionStatus
    expires_at: datetime
    booking_id: str
    required_action: str | None = Field(
        default=None,
        description="Next action required from the human user (e.g. OPEN_BROWSER_SESSION, AUTHENTICATE)",
    )


class BrowserSessionListResponse(RailPilotBaseSchema):
    """List response envelope for browser sessions."""

    sessions: list[BrowserSessionRead]
    count: int
