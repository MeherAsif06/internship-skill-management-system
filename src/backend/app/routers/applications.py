"""Internship Application Tracking endpoints scoped to the authenticated student."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.application import Application
from app.models.internship import Internship
from app.models.student import Student
from app.models.student_internship import StudentInternship
from app.schemas.application import (
    ApplicationCreate,
    ApplicationResponse,
    ApplicationStatus,
    ApplicationStatusUpdate,
)
from app.security import get_current_student

router = APIRouter(prefix="/api/applications", tags=["Application Tracking"])


@router.get("", response_model=list[ApplicationResponse])
def list_applications(
    student_id: int | None = Query(default=None, gt=0),
    application_status: ApplicationStatus | None = Query(default=None, alias="status"),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> list[Application]:
    """View application history for the authenticated student."""
    if student_id is not None and student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own application history.",
        )

    stmt = (
        select(Application)
        .options(joinedload(Application.internship))
        .where(Application.student_id == current_student.id)
        .order_by(Application.applied_at.desc(), Application.id.desc())
    )
    if application_status is not None:
        stmt = stmt.where(Application.status == application_status)
    return list(db.scalars(stmt).all())


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> Application:
    """Retrieve a single application record belonging to the authenticated student."""
    stmt = (
        select(Application)
        .options(joinedload(Application.internship))
        .where(Application.id == application_id)
    )
    application = db.scalar(stmt)
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with id {application_id} was not found.",
        )
    if application.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this application.",
        )
    return application


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def apply_for_internship(
    payload: ApplicationCreate,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> Application:
    """Submit a new internship application for the authenticated student."""
    if payload.student_id is not None and payload.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot submit an application for another student.",
        )

    internship = db.get(Internship, payload.internship_id)
    if not internship or not internship.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Active internship with id {payload.internship_id} was not found.",
        )

    existing = db.scalar(
        select(Application).where(
            Application.student_id == current_student.id,
            Application.internship_id == payload.internship_id,
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied for this internship.",
        )

    application = Application(
        student_id=current_student.id,
        internship_id=payload.internship_id,
        status="Pending",
        applied_at=payload.applied_at or datetime.now(timezone.utc),
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(application)

    existing_link = db.scalar(
        select(StudentInternship).where(
            StudentInternship.student_id == current_student.id,
            StudentInternship.internship_id == payload.internship_id,
        )
    )
    if not existing_link:
        db.add(
            StudentInternship(
                student_id=current_student.id,
                internship_id=payload.internship_id,
                matched_subcategories=internship.required_skills,
            )
        )

    db.commit()

    created = db.scalar(
        select(Application)
        .options(joinedload(Application.internship))
        .where(Application.id == application.id)
    )
    return created  # type: ignore[return-value]


@router.patch("/{application_id}/status", response_model=ApplicationResponse)
def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> Application:
    """Update the tracking status of an internship application."""
    application = db.scalar(
        select(Application)
        .options(joinedload(Application.internship))
        .where(Application.id == application_id)
    )
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with id {application_id} was not found.",
        )
    if application.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update another student's application.",
        )

    application.status = payload.status
    if payload.notes is not None:
        application.notes = payload.notes.strip() or None

    db.commit()
    db.refresh(application)
    return application


@router.delete("/{application_id}", status_code=status.HTTP_200_OK)
def delete_application(
    application_id: int,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Remove an application record belonging to the authenticated student."""
    application = db.get(Application, application_id)
    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Application with id {application_id} was not found.",
        )
    if application.student_id != current_student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot remove another student's application.",
        )
    db.delete(application)
    db.commit()
    return {"message": "Application deleted successfully."}
