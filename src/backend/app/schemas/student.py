"""Lightweight student read schemas compatible with future auth/profile modules."""

from pydantic import BaseModel, ConfigDict


class StudentSummary(BaseModel):
    """Public student identity fields exposed for skill/application association."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    university: str | None = None
    major: str | None = None
    graduation_year: int | None = None
    is_active: bool
    role: str = "student"
