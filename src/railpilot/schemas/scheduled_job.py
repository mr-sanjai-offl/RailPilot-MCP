"""Scheduled job domain Pydantic schemas."""

import uuid
from datetime import datetime

from pydantic import Field

from railpilot.database.models.scheduled_job import JobStatus
from railpilot.schemas.common import IdentifiableSchema, RailPilotBaseSchema, TimestampedSchema


class ScheduledJobBase(RailPilotBaseSchema):
    """Base scheduled job fields."""

    job_type: str = Field(..., max_length=50, description="Job category (e.g., TATKAL_PREP)")
    execute_at: datetime = Field(description="Target execution timestamp (timezone-aware)")


class ScheduledJobCreate(ScheduledJobBase):
    """Payload to schedule a new automation job."""

    user_id: uuid.UUID = Field(description="Owner user UUID")
    booking_id: uuid.UUID | None = Field(None, description="Optional associated booking UUID")
    status: JobStatus = Field(default=JobStatus.PENDING, description="Initial job status")


class ScheduledJobUpdate(RailPilotBaseSchema):
    """Payload to update job status or execution time."""

    execute_at: datetime | None = None
    status: JobStatus | None = None


class ScheduledJobRead(ScheduledJobBase, IdentifiableSchema, TimestampedSchema):
    """Scheduled job representation returned by API."""

    user_id: uuid.UUID
    booking_id: uuid.UUID | None
    status: JobStatus
