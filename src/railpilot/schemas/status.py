"""Diagnostic, health, and status schemas."""

from typing import Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Payload returned by GET /health."""

    status: Literal["ok"] = "ok"
    service: str = "railpilot"
    version: str


class DependencyStatus(BaseModel):
    """Component dependency status description."""

    status: Literal["healthy", "unhealthy", "disabled"]
    latency_ms: float | None = None
    details: str | None = None


class ReadinessResponse(BaseModel):
    """Payload returned by GET /ready."""

    status: Literal["ready", "not_ready"]
    service: str = "railpilot"
    version: str
    dependencies: dict[str, DependencyStatus] = Field(default_factory=dict)


class SystemStatus(BaseModel):
    """Compact structured response returned by MCP railpilot_status tool."""

    service: str = "railpilot"
    version: str
    environment: str
    status: Literal["ready", "degraded", "not_ready"]
