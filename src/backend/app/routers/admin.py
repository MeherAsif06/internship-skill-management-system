"""Admin Dashboard endpoints: platform statistics and user/internship/application management.

Every route in this module requires an authenticated account with the admin role.
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.application import Application
from app.models.internship import Internship
from app.models.skill import Skill
from app.models.student import Student
from app.schemas.admin import (
    ActiveStatusUpdate,
    AdminApplicationListResponse,
    AdminApplicationResponse,
    AdminInternshipListResponse,
    AdminInternshipResponse,
    AdminOverviewResponse,
    AdminUserListResponse,
    AdminUserResponse,
    NameCount,
)
from app.schemas.application import ApplicationStatus
from app.schemas.dashboard import ApplicationStatusSummary
from app.security import get_current_admin

def _disable_admin_cache(response: Response) -> None:
    """Prevent browsers or proxies from serving stale admin dashboard data."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin Dashboard"],
    dependencies=[Depends(get_current_admin), Depends(_disable_admin_cache)],
)

RECENT_ITEMS_LIMIT = 5
TOP_SKILLS_LIMIT = 8


def _contains(column, term: str):
    """Case-insensitive substring match that treats %, _ in the term literally."""
    return func.lower(column).contains(term.strip().lower(), autoescape=True)


def _skills_count_subquery():
    return (
        select(func.count(Skill.id))
        .where(Skill.student_id == Student.id)
        .correlate(Student)
        .scalar_subquery()
    )


def _student_applications_count_subquery():
    return (
        select(func.count(Application.id))
        .where(Application.student_id == Student.id)
        .correlate(Student)
        .scalar_subquery()
    )


def _internship_applications_count_subquery():
    return (
        select(func.count(Application.id))
        .where(Application.internship_id == Internship.id)
        .correlate(Internship)
        .scalar_subquery()
    )


def _to_user_response(
    student: Student, skills_count: int, applications_count: int
) -> AdminUserResponse:
    response = AdminUserResponse.model_validate(student)
    response.skills_count = int(skills_count or 0)
    response.applications_count = int(applications_count or 0)
    return response


def _to_internship_response(
    internship: Internship, applications_count: int
) -> AdminInternshipResponse:
    response = AdminInternshipResponse.model_validate(internship)
    response.applications_count = int(applications_count or 0)
    return response


def _to_application_response(
    application: Application, student: Student, internship: Internship
) -> AdminApplicationResponse:
    return AdminApplicationResponse(
        id=application.id,
        status=application.status,  # type: ignore[arg-type]
        applied_at=application.applied_at,
        notes=application.notes,
        student_id=student.id,
        student_name=student.full_name,
        student_email=student.email,
        internship_id=internship.id,
        internship_title=internship.title,
        internship_company=internship.company,
        internship_source=internship.source_name,
    )


def _get_user_with_counts(db: Session, user_id: int) -> AdminUserResponse:
    row = db.execute(
        select(Student, _skills_count_subquery(), _student_applications_count_subquery())
        .where(Student.id == user_id)
    ).first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} was not found.",
        )
    return _to_user_response(*row)


def _get_manageable_student(db: Session, user_id: int) -> Student:
    """Return a student account that an admin may change (admin accounts are protected)."""
    student = db.get(Student, user_id)
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id {user_id} was not found.",
        )
    if student.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrator accounts cannot be changed from the dashboard.",
        )
    return student


def _get_internship(db: Session, internship_id: int) -> Internship:
    internship = db.get(Internship, internship_id)
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Internship with id {internship_id} was not found.",
        )
    return internship


def _name_counts(rows) -> list[NameCount]:
    return [NameCount(name=str(name), count=int(count)) for name, count in rows]


def _recent_applications(db: Session, limit: int) -> list[AdminApplicationResponse]:
    rows = db.execute(
        select(Application, Student, Internship)
        .join(Student, Student.id == Application.student_id)
        .join(Internship, Internship.id == Application.internship_id)
        .order_by(Application.applied_at.desc(), Application.id.desc())
        .limit(limit)
    ).all()
    return [_to_application_response(*row) for row in rows]


# --------------------------------------------------------------------------- #
# Overview
# --------------------------------------------------------------------------- #


@router.get("/overview", response_model=AdminOverviewResponse)
def get_overview(db: Session = Depends(get_db)) -> AdminOverviewResponse:
    """Return platform-wide counts, breakdowns, and recent activity."""
    week_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)

    total_students = db.scalar(
        select(func.count(Student.id)).where(Student.role == "student")
    ) or 0
    active_students = db.scalar(
        select(func.count(Student.id)).where(
            Student.role == "student", Student.is_active.is_(True)
        )
    ) or 0
    new_students = db.scalar(
        select(func.count(Student.id)).where(
            Student.role == "student", Student.created_at >= week_ago
        )
    ) or 0

    total_internships = db.scalar(select(func.count(Internship.id))) or 0
    active_internships = db.scalar(
        select(func.count(Internship.id)).where(Internship.is_active.is_(True))
    ) or 0

    status_rows = db.execute(
        select(Application.status, func.count(Application.id)).group_by(
            Application.status
        )
    ).all()
    counts_by_status = {row[0]: int(row[1]) for row in status_rows}
    status_summary = ApplicationStatusSummary(
        pending=counts_by_status.get("Pending", 0),
        under_review=counts_by_status.get("Under Review", 0),
        accepted=counts_by_status.get("Accepted", 0),
        rejected=counts_by_status.get("Rejected", 0),
    )

    total_skills = db.scalar(select(func.count(Skill.id))) or 0
    top_skill_rows = db.execute(
        select(
            func.min(Skill.name),
            func.count(func.distinct(Skill.student_id)).label("owners"),
        )
        .group_by(func.lower(Skill.name))
        .order_by(func.count(func.distinct(Skill.student_id)).desc(), func.min(Skill.name))
        .limit(TOP_SKILLS_LIMIT)
    ).all()
    category_rows = db.execute(
        select(Skill.category, func.count(Skill.id))
        .group_by(Skill.category)
        .order_by(func.count(Skill.id).desc(), Skill.category)
    ).all()
    source_rows = db.execute(
        select(Internship.source_name, func.count(Internship.id))
        .group_by(Internship.source_name)
        .order_by(func.count(Internship.id).desc(), Internship.source_name)
    ).all()

    recent_student_rows = db.execute(
        select(Student, _skills_count_subquery(), _student_applications_count_subquery())
        .where(Student.role == "student")
        .order_by(Student.created_at.desc(), Student.id.desc())
        .limit(RECENT_ITEMS_LIMIT)
    ).all()

    return AdminOverviewResponse(
        total_students=int(total_students),
        active_students=int(active_students),
        inactive_students=int(total_students) - int(active_students),
        new_students_last_7_days=int(new_students),
        total_internships=int(total_internships),
        active_internships=int(active_internships),
        inactive_internships=int(total_internships) - int(active_internships),
        total_applications=sum(counts_by_status.values()),
        status_summary=status_summary,
        total_skills=int(total_skills),
        top_skills=_name_counts(top_skill_rows),
        skills_by_category=_name_counts(category_rows),
        internships_by_source=_name_counts(source_rows),
        recent_students=[_to_user_response(*row) for row in recent_student_rows],
        recent_applications=_recent_applications(db, RECENT_ITEMS_LIMIT),
    )


# --------------------------------------------------------------------------- #
# Users
# --------------------------------------------------------------------------- #


@router.get("/users", response_model=AdminUserListResponse)
def list_users(
    search: str | None = Query(default=None, max_length=120),
    role: str | None = Query(default=None, pattern="^(student|admin)$"),
    is_active: bool | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> AdminUserListResponse:
    """List user accounts with optional search, role, and active-status filters."""
    conditions = []
    if search and search.strip():
        conditions.append(
            or_(_contains(Student.full_name, search), _contains(Student.email, search))
        )
    if role:
        conditions.append(Student.role == role)
    if is_active is not None:
        conditions.append(Student.is_active.is_(is_active))

    total = db.scalar(select(func.count(Student.id)).where(*conditions)) or 0
    rows = db.execute(
        select(Student, _skills_count_subquery(), _student_applications_count_subquery())
        .where(*conditions)
        .order_by(Student.created_at.desc(), Student.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return AdminUserListResponse(
        items=[_to_user_response(*row) for row in rows], total=int(total)
    )


@router.patch("/users/{user_id}/status", response_model=AdminUserResponse)
def set_user_active_status(
    user_id: int,
    payload: ActiveStatusUpdate,
    db: Session = Depends(get_db),
) -> AdminUserResponse:
    """Activate or deactivate a student account (deactivated students cannot sign in)."""
    student = _get_manageable_student(db, user_id)
    student.is_active = payload.is_active
    db.commit()
    return _get_user_with_counts(db, user_id)


@router.delete("/users/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(user_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    """Permanently delete a student account with their skills and applications."""
    student = _get_manageable_student(db, user_id)
    db.delete(student)
    db.commit()
    return {"message": "User deleted successfully."}


# --------------------------------------------------------------------------- #
# Internships
# --------------------------------------------------------------------------- #


@router.get("/internships", response_model=AdminInternshipListResponse)
def list_internships(
    search: str | None = Query(default=None, max_length=120),
    source: str | None = Query(default=None, max_length=100),
    is_active: bool | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> AdminInternshipListResponse:
    """List every stored internship with search, source, and visibility filters."""
    conditions = []
    if search and search.strip():
        conditions.append(
            or_(_contains(Internship.title, search), _contains(Internship.company, search))
        )
    if source:
        conditions.append(Internship.source_name == source)
    if is_active is not None:
        conditions.append(Internship.is_active.is_(is_active))

    total = db.scalar(select(func.count(Internship.id)).where(*conditions)) or 0
    rows = db.execute(
        select(Internship, _internship_applications_count_subquery())
        .where(*conditions)
        .order_by(Internship.created_at.desc(), Internship.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return AdminInternshipListResponse(
        items=[_to_internship_response(*row) for row in rows], total=int(total)
    )


@router.patch("/internships/{internship_id}/status", response_model=AdminInternshipResponse)
def set_internship_active_status(
    internship_id: int,
    payload: ActiveStatusUpdate,
    db: Session = Depends(get_db),
) -> AdminInternshipResponse:
    """Show or hide an internship listing without deleting it."""
    internship = _get_internship(db, internship_id)
    internship.is_active = payload.is_active
    db.commit()
    count = db.scalar(
        select(func.count(Application.id)).where(
            Application.internship_id == internship_id
        )
    )
    return _to_internship_response(internship, count or 0)


@router.delete("/internships/{internship_id}", status_code=status.HTTP_200_OK)
def delete_internship(
    internship_id: int, db: Session = Depends(get_db)
) -> dict[str, str]:
    """Permanently delete an internship listing and the applications linked to it."""
    internship = _get_internship(db, internship_id)
    db.delete(internship)
    db.commit()
    return {"message": "Internship deleted successfully."}


# --------------------------------------------------------------------------- #
# Applications (read-only monitoring)
# --------------------------------------------------------------------------- #


@router.get("/applications", response_model=AdminApplicationListResponse)
def list_applications(
    search: str | None = Query(default=None, max_length=120),
    application_status: ApplicationStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> AdminApplicationListResponse:
    """List applications from all students (matching student or internship text)."""
    conditions = []
    if search and search.strip():
        conditions.append(
            or_(
                _contains(Student.full_name, search),
                _contains(Student.email, search),
                _contains(Internship.title, search),
                _contains(Internship.company, search),
            )
        )
    if application_status:
        conditions.append(Application.status == application_status)

    base = (
        select(Application, Student, Internship)
        .join(Student, Student.id == Application.student_id)
        .join(Internship, Internship.id == Application.internship_id)
        .where(*conditions)
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        base.order_by(Application.applied_at.desc(), Application.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return AdminApplicationListResponse(
        items=[_to_application_response(*row) for row in rows], total=int(total)
    )
