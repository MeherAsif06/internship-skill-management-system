
"""Response schema for Skill Gap Analysis."""

from pydantic import BaseModel, Field


class SkillGapResponse(BaseModel):
    """Represents the comparison between student and internship skills."""

    internship_id: int
    internship_title: str
    company: str

    identified_skills: list[str] = Field(default_factory=list)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)

    match_percentage: float | None = None
    message: str
