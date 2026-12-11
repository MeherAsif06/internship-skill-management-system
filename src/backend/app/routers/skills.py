"""Skill Management CRUD endpoints scoped to the authenticated student."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.skill import Skill
from app.models.student import Student
from app.schemas.skill import SkillCreate, SkillResponse, SkillUpdate
from app.security import get_current_student

router = APIRouter(prefix="/api/skills", tags=["Skill Management"])


@router.get("", response_model=list[SkillResponse])
def list_skills(
    student_id: int | None = Query(default=None, gt=0),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> list[Skill]:
    """View all added skills for the authenticated student."""
    if student_id is not None and student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own skills.",
        )

    stmt = (
        select(Skill)
        .where(Skill.student_id == current_student.id)
        .order_by(Skill.updated_at.desc(), Skill.id.desc())
    )
    return list(db.scalars(stmt).all())


@router.get("/{skill_id}", response_model=SkillResponse)
def get_skill(
    skill_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> Skill:
    """Retrieve a single skill owned by the authenticated student."""
    skill = db.get(Skill, skill_id)
    if not skill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Skill with id {skill_id} was not found.",
        )
    if skill.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this skill record.",
        )
    return skill


@router.post("", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)
def create_skill(
    payload: SkillCreate,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> Skill:
    """Add a new skill connected to the authenticated student's record."""
    if payload.student_id is not None and payload.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot add skills to another student's account.",
        )

    existing = db.scalar(
        select(Skill).where(
            Skill.student_id == current_student.id,
            func.lower(Skill.name) == payload.name.lower(),
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Skill '{payload.name}' already exists for your account.",
        )

    skill = Skill(
        student_id=current_student.id,
        name=payload.name,
        category=payload.category,
        proficiency_level=payload.proficiency_level,
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


@router.put("/{skill_id}", response_model=SkillResponse)
def update_skill(
    skill_id: int,
    payload: SkillUpdate,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> Skill:
    """Edit an existing skill owned by the authenticated student."""
    skill = db.get(Skill, skill_id)
    if not skill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Skill with id {skill_id} was not found.",
        )
    if skill.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot edit another student's skill.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update.",
        )

    if "name" in updates and updates["name"] is not None:
        duplicate = db.scalar(
            select(Skill).where(
                Skill.student_id == current_student.id,
                func.lower(Skill.name) == updates["name"].lower(),
                Skill.id != skill_id,
            )
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Skill '{updates['name']}' already exists for your account.",
            )

    for field, value in updates.items():
        if value is not None:
            setattr(skill, field, value)

    db.commit()
    db.refresh(skill)
    return skill


@router.delete("/{skill_id}", status_code=status.HTTP_200_OK)
def delete_skill(
    skill_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Delete a skill record owned by the authenticated student."""
    skill = db.get(Skill, skill_id)
    if not skill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Skill with id {skill_id} was not found.",
        )
    if skill.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot delete another student's skill.",
        )
    db.delete(skill)
    db.commit()
    return {"message": "Skill deleted successfully."}
