"""Student registration, login, and authenticated session endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.student import Student
from app.schemas.auth import (
    GMAIL_DOMAIN,
    GMAIL_ONLY_ERROR,
    AuthResponse,
    StudentLoginRequest,
    StudentRegisterRequest,
)
from app.schemas.student import StudentSummary
from app.security import (
    create_access_token,
    get_current_student,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_student(
    payload: StudentRegisterRequest, db: Session = Depends(get_db)
) -> AuthResponse:
    """Register a new student account with a securely hashed password."""
    existing = db.scalar(
        select(Student).where(func.lower(Student.email) == payload.email.lower())
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead.",
        )

    student = Student(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        university=payload.university.strip() if payload.university else None,
        major=payload.major.strip() if payload.major else None,
        graduation_year=payload.graduation_year,
        role="student",
        is_active=True,
    )
    db.add(student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead.",
        )
    db.refresh(student)

    token = create_access_token(student.id, student.email)
    return AuthResponse(
        access_token=token,
        student=StudentSummary.model_validate(student),
    )


@router.post("/login", response_model=AuthResponse)
def login_student(
    payload: StudentLoginRequest, db: Session = Depends(get_db)
) -> AuthResponse:
    """Authenticate an existing student by email and password."""
    student = db.scalar(
        select(Student).where(func.lower(Student.email) == payload.email.lower())
    )
    if not student or not verify_password(payload.password, student.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not student.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This student account is inactive.",
        )

    if student.role != "admin" and not student.email.lower().endswith(f"@{GMAIL_DOMAIN}"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=GMAIL_ONLY_ERROR,
        )

    token = create_access_token(student.id, student.email)
    return AuthResponse(
        access_token=token,
        student=StudentSummary.model_validate(student),
    )


@router.get("/me", response_model=StudentSummary)
def get_authenticated_student(
    current_student: Student = Depends(get_current_student),
) -> Student:
    """Return the currently authenticated student's profile."""
    return current_student
