"""Pydantic schemas package."""

from app.schemas.application import (
    ALLOWED_APPLICATION_STATUSES,
    ApplicationCreate,
    ApplicationResponse,
    ApplicationStatusUpdate,
)
from app.schemas.auth import (
    AuthResponse,
    StudentLoginRequest,
    StudentRegisterRequest,
)
from app.schemas.dashboard import ApplicationStatusSummary, DashboardResponse
from app.schemas.internship import (
    InternshipResponse,
    InternshipSearchOptionsResponse,
    InternshipSearchRequest,
    InternshipSearchResponse,
    ScraperSourceInfo,
)
from app.schemas.skill import (
    ALLOWED_PROFICIENCY_LEVELS,
    SkillCreate,
    SkillResponse,
    SkillUpdate,
)
from app.schemas.student import StudentSummary

__all__ = [
    "ALLOWED_APPLICATION_STATUSES",
    "ALLOWED_PROFICIENCY_LEVELS",
    "ApplicationCreate",
    "ApplicationResponse",
    "ApplicationStatusSummary",
    "ApplicationStatusUpdate",
    "AuthResponse",
    "DashboardResponse",
    "InternshipResponse",
    "InternshipSearchOptionsResponse",
    "InternshipSearchRequest",
    "InternshipSearchResponse",
    "ScraperSourceInfo",
    "SkillCreate",
    "SkillResponse",
    "SkillUpdate",
    "StudentLoginRequest",
    "StudentRegisterRequest",
    "StudentSummary",
]
