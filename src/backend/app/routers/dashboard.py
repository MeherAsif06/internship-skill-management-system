"""Student Dashboard summary endpoint scoped to the authenticated student."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.application import Application
from app.models.internship import Internship
from app.models.skill import Skill
from app.models.student import Student
from app.models.student_internship import StudentInternship
from app.schemas.dashboard import ApplicationStatusSummary, DashboardResponse
from app.schemas.student import StudentSummary
from app.security import get_current_student

router = APIRouter(prefix="/api/dashboard", tags=["Student Dashboard"])


def _build_dashboard(student: Student, db: Session) -> DashboardResponse:
    total_skills = (
        db.scalar(select(func.count(Skill.id)).where(Skill.student_id == student.id))
        or 0
    )
    available_internships = (
        db.scalar(
            select(func.count(StudentInternship.id))
            .join(Internship, Internship.id == StudentInternship.internship_id)
            .where(
                StudentInternship.student_id == student.id,
                Internship.is_active.is_(True),
            )
        )
        or 0
    )

    status_rows = db.execute(
        select(Application.status, func.count(Application.id))
        .where(Application.student_id == student.id)
        .group_by(Application.status)
    ).all()
    counts_by_status = {row[0]: int(row[1]) for row in status_rows}
    total_applications = sum(counts_by_status.values())

    status_summary = ApplicationStatusSummary(
        pending=counts_by_status.get("Pending", 0),
        under_review=counts_by_status.get("Under Review", 0),
        accepted=counts_by_status.get("Accepted", 0),
        rejected=counts_by_status.get("Rejected", 0),
    )

    recent_applications = list(
        db.scalars(
            select(Application)
            .options(joinedload(Application.internship))
            .where(Application.student_id == student.id)
            .order_by(Application.applied_at.desc(), Application.id.desc())
            .limit(5)
        ).all()
    )

    category_rows = db.execute(
        select(Skill.category, func.count(Skill.id))
        .where(Skill.student_id == student.id)
        .group_by(Skill.category)
    ).all()
    skills_by_category = {row[0]: int(row[1]) for row in category_rows}

    return DashboardResponse(
        student=StudentSummary.model_validate(student),
        total_skills=int(total_skills),
        available_internships=int(available_internships),
        total_applications=total_applications,
        status_summary=status_summary,
        recent_applications=recent_applications,  # type: ignore[arg-type]
        skills_by_category=skills_by_category,
    )


@router.get("", response_model=DashboardResponse)
def get_my_dashboard(
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    """Return dashboard counts, status summaries, and recent applications for the logged-in student."""
    return _build_dashboard(current_student, db)


@router.get("/{student_id}", response_model=DashboardResponse)
def get_student_dashboard(
    student_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    """Return dashboard summary when student_id matches the authenticated student."""
    if student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own dashboard.",
        )
    return _build_dashboard(current_student, db)
