
"""Skill Gap Analysis endpoint for authenticated students."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.internship import Internship
from app.models.skill import Skill
from app.models.student import Student
from app.models.student_internship import StudentInternship
from app.schemas.skill_gap import SkillGapResponse
from app.security import get_current_student
from app.utils.skill_extractor import SKILL_ALIASES, extract_skills

router = APIRouter(prefix="/api/skill-gap", tags=["Skill Gap Analysis"])


def normalize_skill_name(skill_name: str) -> str:
    """Convert common skill names and abbreviations to canonical names."""
    cleaned_name = skill_name.strip().casefold()

    for canonical_name, aliases in SKILL_ALIASES.items():
        if cleaned_name == canonical_name.casefold():
            return canonical_name

        if cleaned_name in {alias.casefold() for alias in aliases}:
            return canonical_name

    return cleaned_name


@router.get("/{internship_id}", response_model=SkillGapResponse)
def analyze_skill_gap(
    internship_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> SkillGapResponse:
    """Compare the student's saved skills with an internship's identified skills."""

    internship = db.get(Internship, internship_id)

    if not internship or not internship.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship not found or is not available.",
        )

    association = db.scalar(
        select(StudentInternship.id).where(
            StudentInternship.student_id == current_student.id,
            StudentInternship.internship_id == internship_id,
        )
    )

    if association is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Internship not found or is not available to this student.",
        )

    student_skills = db.scalars(
        select(Skill).where(Skill.student_id == current_student.id)
    ).all()

    identified_skills = extract_skills(internship.description)

    saved_skill_names = {
        normalize_skill_name(skill.name)
        for skill in student_skills
    }

    matched_skills = [
        skill
        for skill in identified_skills
        if normalize_skill_name(skill) in saved_skill_names
    ]

    missing_skills = [
        skill
        for skill in identified_skills
        if normalize_skill_name(skill) not in saved_skill_names
    ]

    total_required = len(identified_skills)
    matched_count = len(matched_skills)

    match_percentage = (
        round((matched_count / total_required) * 100, 2)
        if total_required > 0
        else None
    )

    message = (
        "No recognizable technical skills could be identified "
        "from this internship description."
        if total_required == 0
        else "Skill gap analysis completed successfully."
    )

    return SkillGapResponse(
        internship_id=internship.id,
        internship_title=internship.title,
        company=internship.company,
        identified_skills=identified_skills,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        match_percentage=match_percentage,
        message=message,
    )
