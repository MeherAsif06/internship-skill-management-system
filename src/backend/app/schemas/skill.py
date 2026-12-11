"""Validation schemas for Skill Management."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ALLOWED_PROFICIENCY_LEVELS = ("Beginner", "Intermediate", "Advanced", "Expert")
ProficiencyLevel = Literal["Beginner", "Intermediate", "Advanced", "Expert"]


def _clean_non_empty(value: str, field_name: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ValueError(f"{field_name} cannot be blank.")
    return cleaned


class SkillBase(BaseModel):
    """Shared fields for student skill creation and display."""

    name: str = Field(..., min_length=1, max_length=100, examples=["Python"])
    category: str = Field(..., min_length=1, max_length=80, examples=["Programming"])
    proficiency_level: ProficiencyLevel = Field(..., examples=["Intermediate"])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_non_empty(value, "Skill name")

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        return _clean_non_empty(value, "Skill category")


class SkillCreate(SkillBase):
    """Payload to add a new skill connected to the authenticated student."""

    student_id: int | None = Field(default=None, gt=0)


class SkillUpdate(BaseModel):
    """Payload to edit an existing skill."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    proficiency_level: ProficiencyLevel | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_non_empty(value, "Skill name")

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_non_empty(value, "Skill category")


class SkillResponse(SkillBase):
    """Serialized skill record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    created_at: datetime
    updated_at: datetime
