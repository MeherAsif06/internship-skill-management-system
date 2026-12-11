"""Tests for Student Registration, Login, and Per-Student Data Isolation."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.internship import Internship
from app.models.student import Student


def test_register_login_and_me(client: TestClient, db_session: Session) -> None:
    register_resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Zainab Ali",
            "email": "Zainab.Ali@University.EDU",
            "password": "MySecretPassword1",
            "university": "FAST NUCES",
            "major": "Computer Science",
        },
    )
    assert register_resp.status_code == 201
    data = register_resp.json()
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["student"]["email"] == "zainab.ali@university.edu"
    assert data["student"]["full_name"] == "Zainab Ali"

    # Password must be hashed, never stored in plain text
    stored = db_session.scalar(
        select(Student).where(Student.email == "zainab.ali@university.edu")
    )
    assert stored is not None
    assert stored.password_hash is not None
    assert stored.password_hash != "MySecretPassword1"
    assert stored.password_hash.startswith("$2")

    # Duplicate registration rejected (case-insensitive)
    dup_resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another User",
            "email": "zainab.ali@university.edu",
            "password": "Password999",
        },
    )
    assert dup_resp.status_code == 409

    # Login with valid password succeeds
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "zainab.ali@university.edu", "password": "MySecretPassword1"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    # /api/auth/me returns authenticated user
    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "zainab.ali@university.edu"

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "zainab.ali@university.edu", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401


def test_student_data_is_isolated(
    client: TestClient,
    sample_student: Student,
    second_student: Student,
    auth_headers: dict[str, str],
    second_auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    # Unauthenticated requests are rejected
    assert client.get("/api/skills").status_code == 401
    assert client.get("/api/applications").status_code == 401
    assert client.get("/api/dashboard").status_code == 401

    # Student 1 creates a skill and an application
    skill_resp = client.post(
        "/api/skills",
        headers=auth_headers,
        json={"name": "Python", "category": "Programming", "proficiency_level": "Advanced"},
    )
    assert skill_resp.status_code == 201
    skill_id = skill_resp.json()["id"]

    app_resp = client.post(
        "/api/applications",
        headers=auth_headers,
        json={"internship_id": sample_internship.id},
    )
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    # Student 2 sees 0 skills, 0 applications, 0 available internships, and cannot access/modify Student 1's records
    assert client.get("/api/skills", headers=second_auth_headers).json() == []
    assert client.get("/api/applications", headers=second_auth_headers).json() == []
    assert client.get("/api/internships", headers=second_auth_headers).json() == []

    dash2 = client.get("/api/dashboard", headers=second_auth_headers).json()
    assert dash2["student"]["id"] == second_student.id
    assert dash2["total_skills"] == 0
    assert dash2["available_internships"] == 0
    assert dash2["total_applications"] == 0
    assert dash2["recent_applications"] == []

    assert client.get(f"/api/skills/{skill_id}", headers=second_auth_headers).status_code == 403
    assert (
        client.put(
            f"/api/skills/{skill_id}",
            headers=second_auth_headers,
            json={"proficiency_level": "Beginner"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/skills/{skill_id}", headers=second_auth_headers).status_code == 403
    assert (
        client.patch(
            f"/api/applications/{app_id}/status",
            headers=second_auth_headers,
            json={"status": "Accepted"},
        ).status_code
        == 403
    )
    assert (
        client.get(f"/api/dashboard/{sample_student.id}", headers=second_auth_headers).status_code
        == 403
    )


def test_new_student_starts_empty_even_with_existing_global_internships(
    client: TestClient,
    sample_internship: Internship,
) -> None:
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Fresh Student",
            "email": "fresh.student@university.edu",
            "password": "Password123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Global internships table already contains sample_internship,
    # but a newly registered student must start with empty dashboard & listings
    dash = client.get("/api/dashboard", headers=headers).json()
    assert dash["total_skills"] == 0
    assert dash["available_internships"] == 0
    assert dash["total_applications"] == 0
    assert dash["recent_applications"] == []
    assert client.get("/api/internships", headers=headers).json() == []
