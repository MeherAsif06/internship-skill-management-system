"""Tests for Student Registration, Login, Gmail-only Validation, and Data Isolation."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.internship import Internship
from app.models.student import Student
from app.security import create_access_token, hash_password, verify_password

GMAIL_ONLY_ERROR = "Only valid @gmail.com email addresses are allowed."


def test_register_login_and_me(client: TestClient, db_session: Session) -> None:
    register_resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Zainab Ali",
            "email": "Zainab.Ali@Gmail.COM",
            "password": "MySecretPassword1",
            "university": "FAST NUCES",
            "major": "Computer Science",
        },
    )
    assert register_resp.status_code == 201
    data = register_resp.json()
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["student"]["email"] == "zainab.ali@gmail.com"
    assert data["student"]["full_name"] == "Zainab Ali"

    # Password must be hashed, never stored in plain text
    stored = db_session.scalar(
        select(Student).where(Student.email == "zainab.ali@gmail.com")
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
            "email": "zainab.ali@gmail.com",
            "password": "Password999",
        },
    )
    assert dup_resp.status_code == 409

    # Login with valid password succeeds
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "zainab.ali@gmail.com", "password": "MySecretPassword1"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    # /api/auth/me returns authenticated user
    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "zainab.ali@gmail.com"

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "zainab.ali@gmail.com", "password": "WrongPassword"},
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
            "email": "fresh.student@gmail.com",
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
            "email": "  Ayesha.Siddiqui@GMAIL.COM  ",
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
    assert body["student"]["email"] == "ayesha.siddiqui@gmail.com"
    assert body["student"]["university"] == "FAST NUCES"
    assert body["student"]["major"] is None

    stored = db_session.scalar(
        select(Student).where(Student.email == "ayesha.siddiqui@gmail.com")
    )
    assert stored is not None
    assert stored.password_hash is not None
    assert stored.password_hash.startswith("$2")
    assert verify_password("ValidPassword123", stored.password_hash) is True
    assert verify_password("WrongPassword123", stored.password_hash) is False

    # Login, /me, /students/me, and /admin/users must never expose password_hash
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "  AYESHA.SIDDIQUI@GMAIL.COM ", "password": "ValidPassword123"},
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
        email="admin.audit@gmail.com",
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


def test_gmail_aria_accepted_on_signup_and_login(
    client: TestClient, db_session: Session
) -> None:
    reg_resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aria Khan",
            "email": "aria@gmail.com",
            "password": "ValidPassword1",
        },
    )
    assert reg_resp.status_code == 201
    assert reg_resp.json()["student"]["email"] == "aria@gmail.com"
    assert db_session.scalar(select(Student).where(Student.email == "aria@gmail.com")) is not None

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "aria@gmail.com", "password": "ValidPassword1"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["student"]["email"] == "aria@gmail.com"


@pytest.mark.parametrize(
    "bad_email",
    [
        "",
        "   ",
        "aria",
        "aria@",
        "@gmail.com",
        "aria@invalid",
        "aria@.com",
        "a@b.c",
        "aria..khan@gmail.com",
        ".aria@gmail.com",
        "aria.@gmail.com",
        "aria khan@gmail.com",
        "aria@gail.com",
        "aria@gamil.com",
        "aria@gmial.com",
        "aria@gmail.co",
        "aria@gmail.con",
        "aria@yahoo.com",
        "aria@outlook.com",
        "aria@hotmail.com",
        "aria@nu.edu.pk",
        "aria@company.co.uk",
        "aria@sub.gmail.com",
        "aria@gmail.com.pk",
        "aria@notgmail.com",
    ],
)
def test_register_rejects_non_gmail_and_invalid_emails_without_creating_record(
    client: TestClient, db_session: Session, bad_email: str
) -> None:
    before_count = db_session.scalar(select(func.count(Student.id))) or 0
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aria Test",
            "email": bad_email,
            "password": "ValidPassword1",
        },
    )
    assert resp.status_code == 422
    if bad_email.strip():
        assert GMAIL_ONLY_ERROR in resp.text
    after_count = db_session.scalar(select(func.count(Student.id))) or 0
    assert after_count == before_count


@pytest.mark.parametrize(
    "bad_email",
    [
        "",
        "   ",
        "not-an-email",
        "a@b.c",
        "aria@invalid",
        "aria@.com",
        "aria..khan@gmail.com",
    ],
)
def test_login_rejects_malformed_emails(
    client: TestClient, bad_email: str
) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"email": bad_email, "password": "ValidPassword1"},
    )
    assert resp.status_code == 422


def test_existing_admin_example_com_can_log_in_and_access_admin_dashboard(
    client: TestClient, db_session: Session
) -> None:
    admin = Student(
        full_name="Shared Admin",
        email="admin@example.com",
        password_hash=hash_password("AdminSecret123"),
        role="admin",
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    # Admin login with non-Gmail address must succeed
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "AdminSecret123"},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["student"]["email"] == "admin@example.com"
    assert body["student"]["role"] == "admin"
    assert "password_hash" not in login_resp.text

    # Admin token can access admin dashboard
    overview = client.get(
        "/api/admin/overview",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert overview.status_code == 200

    # Wrong password for admin@example.com returns identical 401 error
    bad_pw = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "WrongPassword999"},
    )
    unknown = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword999"},
    )
    assert bad_pw.status_code == 401
    assert unknown.status_code == 401
    assert bad_pw.json()["detail"] == unknown.json()["detail"] == "Invalid email or password."


def test_non_gmail_student_cannot_register_as_admin_example_com(
    client: TestClient, db_session: Session
) -> None:
    before_count = db_session.scalar(select(func.count(Student.id))) or 0
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Fake Admin",
            "email": "admin@example.com",
            "password": "ValidPassword1",
            "role": "admin",
        },
    )
    assert resp.status_code == 422
    assert GMAIL_ONLY_ERROR in resp.text
    after_count = db_session.scalar(select(func.count(Student.id))) or 0
    assert after_count == before_count


def test_existing_non_gmail_student_cannot_log_in_and_record_is_preserved(
    client: TestClient, db_session: Session
) -> None:
    legacy = Student(
        full_name="Legacy User",
        email="legacy.student@nu.edu.pk",
        password_hash=hash_password("ValidPassword1"),
        role="student",
        is_active=True,
    )
    db_session.add(legacy)
    db_session.commit()
    db_session.refresh(legacy)

    resp = client.post(
        "/api/auth/login",
        json={"email": "legacy.student@nu.edu.pk", "password": "ValidPassword1"},
    )
    assert resp.status_code == 403
    assert resp.json()["detail"] == GMAIL_ONLY_ERROR

    # Wrong password on non-Gmail student still returns generic 401 (no enumeration)
    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": "legacy.student@nu.edu.pk", "password": "WrongPassword1"},
    )
    assert wrong_pw.status_code == 401
    assert wrong_pw.json()["detail"] == "Invalid email or password."

    # Existing record must remain intact in database with student role preserved
    still_there = db_session.get(Student, legacy.id)
    assert still_there is not None
    assert still_there.email == "legacy.student@nu.edu.pk"
    assert still_there.role == "student"


def test_normal_gmail_student_cannot_access_admin_dashboard(
    client: TestClient, sample_student: Student, auth_headers: dict[str, str]
) -> None:
    assert sample_student.role == "student"
    for endpoint in (
        "/api/admin/overview",
        "/api/admin/users",
        "/api/admin/internships",
        "/api/admin/applications",
    ):
        assert client.get(endpoint, headers=auth_headers).status_code == 403


def test_existing_gmail_account_can_still_log_in(
    client: TestClient, sample_student: Student
) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"email": sample_student.email, "password": "StrongPass123"},
    )
    assert resp.status_code == 200
    assert resp.json()["student"]["email"] == sample_student.email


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
            "email": "namecheck@gmail.com",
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
            "email": "pwcheck@gmail.com",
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
            "email": "race@gmail.com",
            "password": "ValidPassword1",
        },
    )
    assert resp.status_code == 409


@pytest.mark.parametrize("password", ["", "   "])
def test_login_rejects_blank_password(client: TestClient, password: str) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"email": "student@gmail.com", "password": password},
    )
    assert resp.status_code == 422


def test_login_nonexistent_and_wrong_password_return_identical_error(
    client: TestClient, sample_student: Student
) -> None:
    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": sample_student.email, "password": "WrongPassword999"},
    )
    unknown_user = client.post(
        "/api/auth/login",
        json={"email": "does.not.exist@gmail.com", "password": "WrongPassword999"},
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
