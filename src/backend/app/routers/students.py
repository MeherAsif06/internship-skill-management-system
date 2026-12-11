"""Authenticated student profile read endpoint."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.models.student import Student
from app.schemas.student import StudentSummary
from app.security import get_current_student

router = APIRouter(prefix="/api/students", tags=["Students"])


@router.get("/me", response_model=StudentSummary)
def get_my_profile(
    current_student: Student = Depends(get_current_student),
) -> Student:
    """Return the authenticated student's profile summary."""
    return current_student


@router.get("/{student_id}", response_model=StudentSummary)
def get_student(
    student_id: int,
    current_student: Student = Depends(get_current_student),
) -> Student:
    """Return the authenticated student's own record (forbids cross-student reads)."""
    if student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own student record.",
        )
    return current_student
