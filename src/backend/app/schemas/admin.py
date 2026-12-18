"""Schemas for the Admin Dashboard (platform-wide monitoring and management)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.application import ApplicationStatus
from app.schemas.dashboard import ApplicationStatusSummary
from app.schemas.internship import InternshipResponse


class ActiveStatusUpdate(BaseModel):
    """Payload to activate or deactivate a user account or internship listing."""

    is_active: bool


class NameCount(BaseModel):
    """A label paired with how many records belong to it."""

    name: str
    count: int


class AdminUserResponse(BaseModel):
    """Student or admin account as seen by an administrator."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    university: str | None = None
    major: str | None = None
    graduation_year: int | None = None
    role: str
    is_active: bool
    created_at: datetime
    skills_count: int = 0
    applications_count: int = 0


class AdminUserListResponse(BaseModel):
    """Paginated list of user accounts."""

    items: list[AdminUserResponse]
    total: int


class AdminInternshipResponse(InternshipResponse):
    """Internship listing with the number of applications it received."""

    applications_count: int = 0


class AdminInternshipListResponse(BaseModel):
    """Paginated list of internship listings."""

    items: list[AdminInternshipResponse]
    total: int


class AdminApplicationResponse(BaseModel):
    """Application record flattened with student and internship details."""

    id: int
    status: ApplicationStatus
    applied_at: datetime
    notes: str | None = None
    student_id: int
    student_name: str
    student_email: str
    internship_id: int
    internship_title: str
    internship_company: str
    internship_source: str


class AdminApplicationListResponse(BaseModel):
    """Paginated list of applications across all students."""

    items: list[AdminApplicationResponse]
    total: int


class AdminOverviewResponse(BaseModel):
    """Platform-wide metrics shown on the Admin Dashboard overview."""

    total_students: int
    active_students: int
    inactive_students: int
    new_students_last_7_days: int
    total_internships: int
    active_internships: int
    inactive_internships: int
    total_applications: int
    status_summary: ApplicationStatusSummary
    total_skills: int
    top_skills: list[NameCount]
    skills_by_category: list[NameCount]
    internships_by_source: list[NameCount]
    recent_students: list[AdminUserResponse]
    recent_applications: list[AdminApplicationResponse]
