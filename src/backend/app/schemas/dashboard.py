"""Schemas for the Student Dashboard summary."""

from pydantic import BaseModel

from app.schemas.application import ApplicationResponse
from app.schemas.student import StudentSummary


class ApplicationStatusSummary(BaseModel):
    """Counts of applications grouped by tracking status."""

    pending: int = 0
    under_review: int = 0
    accepted: int = 0
    rejected: int = 0


class DashboardResponse(BaseModel):
    """Aggregated metrics and recent activity for the Student Dashboard."""

    student: StudentSummary
    total_skills: int
    available_internships: int
    total_applications: int
    status_summary: ApplicationStatusSummary
    recent_applications: list[ApplicationResponse]
    skills_by_category: dict[str, int]
