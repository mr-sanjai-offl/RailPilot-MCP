"""Pydantic schemas for scheduled jobs and Tatkal timing."""

import uuid
from datetime import datetime

from pydantic import Field

from railpilot.scheduler.enums import JobStatus, JobType
from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class ScheduledJobRead(IdentifiableSchema, TimestampedSchema):
    """Full representation of a persisted scheduled automation job."""

    user_id: uuid.UUID
    booking_id: uuid.UUID | None = None
    job_type: str = Field(default=JobType.TATKAL_BOOKING.value)
    status: JobStatus = Field(default=JobStatus.SCHEDULED)
    scheduled_for: datetime = Field(description="Deterministic opening execution timestamp")
    tatkal_class: str | None = None
    tatkal_quota: str | None = None
    route_summary: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_code: str | None = None
    error_message: str | None = None


class ScheduleTatkalResponse(RailPilotBaseSchema):
    """Structured response for a newly created or existing Tatkal schedule."""

    job_id: str
    booking_id: str
    status: JobStatus
    scheduled_for: datetime
    tatkal_class: str
    tatkal_quota: str
    route_summary: str
    is_duplicate: bool = False
    message: str


class ScheduledJobListResponse(RailPilotBaseSchema):
    """List envelope for scheduled jobs."""

    jobs: list[ScheduledJobRead]
    count: int
