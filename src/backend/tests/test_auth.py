"""Tests for Student Registration, Login, Validation, and Data Isolation."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.internship import Internship
from app.models.student import Student
from app.security import create_access_token, hash_password, verify_password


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


def test_register_trims_whitespace_and_hides_password_hash(
    client: TestClient, db_session: Session
) -> None:
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "  Ayesha   Siddiqui  ",
            "email": "  Ayesha.Siddiqui@NU.EDU.PK  ",
            "password": "ValidPassword123",
            "university": "  FAST   NUCES  ",
            "major": "   ",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert "password" not in body["student"]
    assert "password_hash" not in body["student"]
    assert "password_hash" not in resp.text
    assert "ValidPassword123" not in resp.text

    assert body["student"]["full_name"] == "Ayesha Siddiqui"
    assert body["student"]["email"] == "ayesha.siddiqui@nu.edu.pk"
    assert body["student"]["university"] == "FAST NUCES"
    assert body["student"]["major"] is None

    stored = db_session.scalar(
        select(Student).where(Student.email == "ayesha.siddiqui@nu.edu.pk")
    )
    assert stored is not None
    assert stored.password_hash is not None
    assert stored.password_hash.startswith("$2")
    assert verify_password("ValidPassword123", stored.password_hash) is True
    assert verify_password("WrongPassword123", stored.password_hash) is False

    # Login, /me, /students/me, and /admin/users must never expose password_hash
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "  AYESHA.SIDDIQUI@NU.EDU.PK ", "password": "ValidPassword123"},
    )
    assert login_resp.status_code == 200
    assert "password_hash" not in login_resp.text
    assert "ValidPassword123" not in login_resp.text

    student_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
    me_resp = client.get("/api/auth/me", headers=student_headers)
    assert me_resp.status_code == 200
    assert "password_hash" not in me_resp.text

    profile_resp = client.get("/api/students/me", headers=student_headers)
    assert profile_resp.status_code == 200
    assert "password_hash" not in profile_resp.text

    admin = Student(
        full_name="Platform Admin",
        email="admin.audit@university.edu",
        password_hash=hash_password("AdminPass123"),
        role="admin",
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    admin_headers = {
        "Authorization": f"Bearer {create_access_token(admin.id, admin.email)}"
    }
    admin_users = client.get("/api/admin/users", headers=admin_headers)
    assert admin_users.status_code == 200
    assert "password_hash" not in admin_users.text


@pytest.mark.parametrize(
    "bad_email",
    [
        "",
        "   ",
        "student",
        "student@",
        "@university.edu",
        "student@invalid",
        "student@.com",
        "a@b.c",
        "student..name@university.edu",
        ".student@university.edu",
        "student.@university.edu",
        "student @university.edu",
        "student@gmail.co",
        "student@gmail.con",
        "student@yahoo.co",
        "student@outlook.con",
        "student@gamil.com",
    ],
)
def test_register_rejects_invalid_and_typo_emails(
    client: TestClient, bad_email: str
) -> None:
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Student",
            "email": bad_email,
            "password": "ValidPassword1",
        },
    )
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "good_email",
    [
        "student@gmail.com",
        "student@nu.edu.pk",
        "intern@company.co.uk",
        "user.name+tag@university.edu",
    ],
)
def test_register_accepts_valid_domains(client: TestClient, good_email: str) -> None:
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Valid Domain Student",
            "email": good_email,
            "password": "ValidPassword1",
        },
    )
    assert resp.status_code == 201


@pytest.mark.parametrize(
    "bad_name",
    [
        "",
        "   ",
        "A",
        "  A  ",
    ],
)
def test_register_rejects_empty_or_short_name(
    client: TestClient, bad_name: str
) -> None:
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": bad_name,
            "email": "namecheck@university.edu",
            "password": "ValidPassword1",
        },
    )
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "weak_password",
    [
        "",
        "        ",
        "Ab12",
        "short1A",
        "OnlyLettersHere",
        "1234567890",
        "A1" * 40,  # > 72 bytes (bcrypt limit)
    ],
)
def test_register_rejects_weak_passwords_without_echoing_input(
    client: TestClient, weak_password: str
) -> None:
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Password Check",
            "email": "pwcheck@university.edu",
            "password": weak_password,
        },
    )
    assert resp.status_code == 422
    # Raw password must never be echoed back in validation errors
    if weak_password.strip():
        assert weak_password not in resp.text


def test_register_duplicate_integrity_error_returns_409(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    def raise_integrity():
        raise IntegrityError("INSERT", {}, Exception("Duplicate entry"))

    monkeypatch.setattr(db_session, "commit", raise_integrity)
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Race Condition Student",
            "email": "race@university.edu",
            "password": "ValidPassword1",
        },
    )
    assert resp.status_code == 409


@pytest.mark.parametrize(
    "email,password",
    [
        ("", "ValidPassword1"),
        ("   ", "ValidPassword1"),
        ("not-an-email", "ValidPassword1"),
        ("a@b.c", "ValidPassword1"),
        ("student@university.edu", ""),
        ("student@university.edu", "   "),
    ],
)
def test_login_rejects_empty_and_malformed_inputs(
    client: TestClient, email: str, password: str
) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 422
    if password.strip():
        assert password not in resp.text


def test_login_nonexistent_and_wrong_password_return_identical_error(
    client: TestClient, sample_student: Student
) -> None:
    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": sample_student.email, "password": "WrongPassword999"},
    )
    unknown_user = client.post(
        "/api/auth/login",
        json={"email": "does.not.exist@university.edu", "password": "WrongPassword999"},
    )
    assert wrong_pw.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_pw.json()["detail"] == unknown_user.json()["detail"]
    assert wrong_pw.json()["detail"] == "Invalid email or password."


def test_bcrypt_salts_are_unique_per_hash() -> None:
    h1 = hash_password("SamePassword1")
    h2 = hash_password("SamePassword1")
    assert h1 != h2
    assert h1.startswith("$2")
    assert h2.startswith("$2")
    assert verify_password("SamePassword1", h1) is True
    assert verify_password("SamePassword1", h2) is True
