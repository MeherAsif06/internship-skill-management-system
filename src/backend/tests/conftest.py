"""Pytest configuration and isolated test database + auth fixtures."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import create_app
from app.models.internship import Internship
from app.models.student import Student
from app.security import create_access_token, hash_password


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create a fresh in-memory SQLite database per test function."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with TestingSessionLocal() as session:
        yield session


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to the isolated test DB."""
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def sample_student(db_session: Session) -> Student:
    """Insert and return a sample registered student record."""
    student = Student(
        full_name="Sabila",
        email="sabila.test@university.edu",
        password_hash=hash_password("StrongPass123"),
        university="Test University",
        major="Software Engineering",
        graduation_year=2027,
    )
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    return student


@pytest.fixture()
def second_student(db_session: Session) -> Student:
    """Insert and return a second student for data-isolation tests."""
    student = Student(
        full_name="Ayesha Khan",
        email="ayesha.test@university.edu",
        password_hash=hash_password("AnotherPass123"),
        university="Test University",
        major="Data Science",
        graduation_year=2027,
    )
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)
    return student


@pytest.fixture()
def auth_headers(sample_student: Student) -> dict[str, str]:
    """Authorization header for sample_student."""
    token = create_access_token(sample_student.id, sample_student.email)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def second_auth_headers(second_student: Student) -> dict[str, str]:
    """Authorization header for second_student."""
    token = create_access_token(second_student.id, second_student.email)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def sample_internship(db_session: Session) -> Internship:
    """Insert and return a sample real-source internship record."""
    internship = Internship(
        title="Software Engineering Intern",
        company="Islamabad Tech Systems",
        location="Islamabad",
        description="Build FastAPI services and SQLAlchemy models in Islamabad.",
        application_url="https://www.jobz.pk/software-intern-islamabad_jobs-999001.html",
        source_name="Jobz.pk",
        required_skills="Software & Web Development",
        is_active=True,
    )
    db_session.add(internship)
    db_session.commit()
    db_session.refresh(internship)
    return internship
