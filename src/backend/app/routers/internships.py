"""Internship browsing and on-demand category/subcategory search endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.internship import Internship
from app.models.student import Student
from app.models.student_internship import StudentInternship
from app.schemas.internship import (
    CategoryGroupSchema,
    InternshipResponse,
    InternshipSearchOptionsResponse,
    InternshipSearchRequest,
    InternshipSearchResponse,
)
from app.scraper.manager import list_scraper_sources, search_internships_on_demand
from app.scraper.search_config import ALLOWED_CITIES, CATEGORY_SUBCATEGORIES, parse_deadline_date
from app.security import get_current_student

router = APIRouter(prefix="/api/internships", tags=["Internships"])

LEGACY_EXCLUDED_SOURCES = ("seed", "realpython_practice", "python_org_jobs")


@router.get("", response_model=list[InternshipResponse])
def list_internships(
    include_inactive: bool = Query(default=False),
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> list[InternshipResponse]:
    """Return only internships explicitly discovered by the authenticated student."""
    stmt = (
        select(Internship, StudentInternship.matched_subcategories)
        .join(StudentInternship, StudentInternship.internship_id == Internship.id)
        .where(
            StudentInternship.student_id == current_student.id,
            Internship.source_name.notin_(LEGACY_EXCLUDED_SOURCES),
        )
        .order_by(StudentInternship.created_at.desc(), Internship.id.desc())
    )
    if not include_inactive:
        stmt = stmt.where(Internship.is_active.is_(True))

    rows = db.execute(stmt).all()
    responses: list[InternshipResponse] = []
    for internship, matched_subcategories in rows:
        deadline_str, is_expired = parse_deadline_date(internship.description)
        item = InternshipResponse.model_validate(internship)
        if matched_subcategories:
            item.required_skills = matched_subcategories
        item.deadline_text = deadline_str
        item.is_potentially_expired = is_expired
        responses.append(item)
    return responses


@router.get("/search/options", response_model=InternshipSearchOptionsResponse)
def get_search_options(
    _current_student: Student = Depends(get_current_student),
) -> InternshipSearchOptionsResponse:
    """Return all 8 main categories, their subcategories, cities, and sources."""
    return InternshipSearchOptionsResponse(
        categories=[
            CategoryGroupSchema(name=name, subcategories=list(subs))
            for name, subs in CATEGORY_SUBCATEGORIES.items()
        ],
        cities=list(ALLOWED_CITIES),
        sources=list_scraper_sources(),
    )


@router.post("/search", response_model=InternshipSearchResponse)
def find_internships(
    payload: InternshipSearchRequest,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> InternshipSearchResponse:
    """Search legitimate internship websites on demand for the authenticated student."""
    return search_internships_on_demand(
        db=db,
        categories=list(payload.categories),
        subcategories=list(payload.subcategories),
        cities=list(payload.cities),
        limit_per_source=payload.limit_per_source,
        student_id=current_student.id,
    )


@router.get("/{internship_id}", response_model=InternshipResponse)
def get_internship(
    internship_id: int,
    _current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
) -> Internship:
    """Retrieve a single internship by ID."""
    internship = db.get(Internship, internship_id)
    if not internship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Internship with id {internship_id} was not found.",
        )
    return internship
