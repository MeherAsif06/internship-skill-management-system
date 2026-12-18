
"""FastAPI application entry point for Internship & Skill Management System."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal, check_database_connection, init_db
from app.routers import (
    admin,
    applications,
    auth,
    dashboard,
    internships,
    skill_gap,
    skills,
    students,
)
from app.seed import seed_sample_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables on startup when database is reachable."""
    ok, _ = check_database_connection()
    if ok:
        init_db()
        with SessionLocal() as db:
            seed_sample_data(db)
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description=(
            "Backend REST API for Skill Management, Internship Application Tracking, "
            "Modular Web Scraping, Student Dashboard, and Admin Dashboard."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.get("/api/health", tags=["Health"])
    def health_check() -> dict[str, str | bool]:
        db_ok, db_message = check_database_connection()
        return {
            "status": "ok" if db_ok else "degraded",
            "database_connected": db_ok,
            "database_message": (
                db_message
                if db_ok
                else "Database unavailable. Check .env credentials and MySQL setup."
            ),
        }

    application.include_router(auth.router)
    application.include_router(students.router)
    application.include_router(skills.router)
    application.include_router(skill_gap.router)
    application.include_router(internships.router)
    application.include_router(applications.router)
    application.include_router(dashboard.router)
    application.include_router(admin.router)

    return application


app = create_app()
