"""Validation schemas for Internship Application Tracking."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.internship import InternshipSummary

ALLOWED_APPLICATION_STATUSES = ("Pending", "Under Review", "Accepted", "Rejected")
ApplicationStatus = Literal["Pending", "Under Review", "Accepted", "Rejected"]


class ApplicationCreate(BaseModel):
    """Payload to apply for an internship."""

    student_id: int | None = Field(default=None, gt=0)
    internship_id: int = Field(..., gt=0)
    applied_at: datetime | None = Field(
        default=None,
        description="Application date/time (defaults to current UTC timestamp).",
    )
    notes: str | None = Field(default=None, max_length=1000)


class ApplicationStatusUpdate(BaseModel):
    """Payload to update the status or notes of an existing application."""

    status: ApplicationStatus
    notes: str | None = Field(default=None, max_length=1000)


class ApplicationResponse(BaseModel):
    """Serialized application record including internship summary details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    internship_id: int
    status: ApplicationStatus
    applied_at: datetime
    notes: str | None = None
    updated_at: datetime
    internship: InternshipSummary
