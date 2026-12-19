"""Tests for the Admin Dashboard module."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.internship import Internship
from app.models.student import Student
from app.security import create_access_token, hash_password


@pytest.fixture()
def admin_user(db_session: Session) -> Student:
    """Insert and return an administrator account."""
    admin = Student(
        full_name="Meher Admin",
        email="admin.test@gmail.com",
        password_hash=hash_password("AdminPass123"),
        role="admin",
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


@pytest.fixture()
def admin_headers(admin_user: Student) -> dict[str, str]:
    token = create_access_token(admin_user.id, admin_user.email)
    return {"Authorization": f"Bearer {token}"}


def _apply(client: TestClient, headers: dict[str, str], internship_id: int) -> int:
    resp = client.post(
        "/api/applications", headers=headers, json={"internship_id": internship_id}
    )
    assert resp.status_code == 201
    return resp.json()["id"]


# --------------------------- access control --------------------------- #


@pytest.mark.parametrize(
    "path",
    [
        "/api/admin/overview",
        "/api/admin/users",
        "/api/admin/internships",
        "/api/admin/applications",
    ],
)
def test_admin_routes_require_authentication(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401


@pytest.mark.parametrize(
    "path",
    [
        "/api/admin/overview",
        "/api/admin/users",
        "/api/admin/internships",
        "/api/admin/applications",
    ],
)
def test_students_cannot_use_admin_routes(
    client: TestClient, auth_headers: dict[str, str], path: str
) -> None:
    assert client.get(path, headers=auth_headers).status_code == 403


def test_students_cannot_change_or_delete_anything(
    client: TestClient,
    auth_headers: dict[str, str],
    second_student: Student,
    sample_internship: Internship,
) -> None:
    body = {"is_active": False}
    assert (
        client.patch(
            f"/api/admin/users/{second_student.id}/status", headers=auth_headers, json=body
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/admin/users/{second_student.id}", headers=auth_headers
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/admin/internships/{sample_internship.id}/status",
            headers=auth_headers,
            json=body,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/admin/internships/{sample_internship.id}", headers=auth_headers
        ).status_code
        == 403
    )


def test_registration_cannot_create_admin(client: TestClient) -> None:
    resp = client.post(
        "/api/auth/register",
        json={
            "full_name": "Sneaky User",
            "email": "sneaky@gmail.com",
            "password": "StrongPass123",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["student"]["role"] == "student"


def test_login_returns_admin_role(client: TestClient, admin_user: Student) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"email": admin_user.email, "password": "AdminPass123"},
    )
    assert resp.status_code == 200
    assert resp.json()["student"]["role"] == "admin"


# ------------------------------ overview ------------------------------ #


def test_overview_counts(
    client: TestClient,
    admin_headers: dict[str, str],
    auth_headers: dict[str, str],
    second_student: Student,
    sample_internship: Internship,
) -> None:
    client.post(
        "/api/skills",
        headers=auth_headers,
        json={"name": "Python", "category": "Programming", "proficiency_level": "Advanced"},
    )
    app_id = _apply(client, auth_headers, sample_internship.id)
    client.patch(
        f"/api/applications/{app_id}/status",
        headers=auth_headers,
        json={"status": "Accepted"},
    )

    resp = client.get("/api/admin/overview", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_students"] == 2  # admins are not counted as students
    assert data["active_students"] == 2
    assert data["inactive_students"] == 0
    assert data["total_internships"] == 1
    assert data["active_internships"] == 1
    assert data["total_applications"] == 1
    assert data["status_summary"]["accepted"] == 1
    assert data["total_skills"] == 1
    assert data["top_skills"] == [{"name": "Python", "count": 1}]
    assert data["skills_by_category"] == [{"name": "Programming", "count": 1}]
    assert data["internships_by_source"] == [{"name": "Jobz.pk", "count": 1}]
    assert len(data["recent_students"]) == 2
    assert all(s["role"] == "student" for s in data["recent_students"])
    assert data["recent_applications"][0]["internship_title"] == sample_internship.title


def test_overview_on_empty_platform(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    data = client.get("/api/admin/overview", headers=admin_headers).json()
    assert data["total_students"] == 0
    assert data["total_applications"] == 0
    assert data["top_skills"] == []
    assert data["recent_applications"] == []


# ------------------------------- users ------------------------------- #


def test_list_users_with_counts_and_filters(
    client: TestClient,
    admin_headers: dict[str, str],
    auth_headers: dict[str, str],
    sample_student: Student,
    second_student: Student,
) -> None:
    client.post(
        "/api/skills",
        headers=auth_headers,
        json={"name": "SQL", "category": "Database", "proficiency_level": "Beginner"},
    )

    everyone = client.get("/api/admin/users", headers=admin_headers).json()
    assert everyone["total"] == 3

    students_only = client.get(
        "/api/admin/users", headers=admin_headers, params={"role": "student"}
    ).json()
    assert students_only["total"] == 2
    sabila = next(u for u in students_only["items"] if u["id"] == sample_student.id)
    assert sabila["skills_count"] == 1
    assert sabila["applications_count"] == 0

    searched = client.get(
        "/api/admin/users", headers=admin_headers, params={"search": "ayesha"}
    ).json()
    assert [u["id"] for u in searched["items"]] == [second_student.id]

    # A literal % must not behave like a wildcard.
    wildcard = client.get(
        "/api/admin/users", headers=admin_headers, params={"search": "%"}
    ).json()
    assert wildcard["total"] == 0


def test_list_users_pagination(
    client: TestClient,
    admin_headers: dict[str, str],
    sample_student: Student,
    second_student: Student,
) -> None:
    page = client.get(
        "/api/admin/users", headers=admin_headers, params={"limit": 1, "offset": 1}
    ).json()
    assert page["total"] == 3
    assert len(page["items"]) == 1


def test_deactivated_student_cannot_log_in(
    client: TestClient, admin_headers: dict[str, str], sample_student: Student
) -> None:
    resp = client.patch(
        f"/api/admin/users/{sample_student.id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False

    login = client.post(
        "/api/auth/login",
        json={"email": sample_student.email, "password": "StrongPass123"},
    )
    assert login.status_code == 403

    reactivated = client.patch(
        f"/api/admin/users/{sample_student.id}/status",
        headers=admin_headers,
        json={"is_active": True},
    )
    assert reactivated.json()["is_active"] is True
    login = client.post(
        "/api/auth/login",
        json={"email": sample_student.email, "password": "StrongPass123"},
    )
    assert login.status_code == 200


def test_admin_cannot_change_or_delete_admin_accounts(
    client: TestClient, admin_headers: dict[str, str], admin_user: Student
) -> None:
    assert (
        client.patch(
            f"/api/admin/users/{admin_user.id}/status",
            headers=admin_headers,
            json={"is_active": False},
        ).status_code
        == 400
    )
    assert (
        client.delete(
            f"/api/admin/users/{admin_user.id}", headers=admin_headers
        ).status_code
        == 400
    )


def test_delete_user_removes_their_data(
    client: TestClient,
    db_session: Session,
    admin_headers: dict[str, str],
    auth_headers: dict[str, str],
    sample_student: Student,
    sample_internship: Internship,
) -> None:
    client.post(
        "/api/skills",
        headers=auth_headers,
        json={"name": "Python", "category": "Programming", "proficiency_level": "Advanced"},
    )
    _apply(client, auth_headers, sample_internship.id)

    resp = client.delete(f"/api/admin/users/{sample_student.id}", headers=admin_headers)
    assert resp.status_code == 200

    db_session.expire_all()
    assert db_session.get(Student, sample_student.id) is None
    assert db_session.query(Application).count() == 0
    # The shared internship listing must survive.
    assert db_session.get(Internship, sample_internship.id) is not None


def test_user_not_found(client: TestClient, admin_headers: dict[str, str]) -> None:
    assert (
        client.patch(
            "/api/admin/users/9999/status", headers=admin_headers, json={"is_active": False}
        ).status_code
        == 404
    )
    assert client.delete("/api/admin/users/9999", headers=admin_headers).status_code == 404


# ----------------------------- internships ----------------------------- #


def test_list_and_filter_internships(
    client: TestClient,
    admin_headers: dict[str, str],
    auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    _apply(client, auth_headers, sample_internship.id)

    data = client.get("/api/admin/internships", headers=admin_headers).json()
    assert data["total"] == 1
    assert data["items"][0]["applications_count"] == 1
    assert data["items"][0]["company"] == sample_internship.company

    assert (
        client.get(
            "/api/admin/internships", headers=admin_headers, params={"search": "islamabad"}
        ).json()["total"]
        == 1
    )
    assert (
        client.get(
            "/api/admin/internships", headers=admin_headers, params={"source": "Mustakbil"}
        ).json()["total"]
        == 0
    )


def test_hide_internship_blocks_new_applications(
    client: TestClient,
    admin_headers: dict[str, str],
    auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    resp = client.patch(
        f"/api/admin/internships/{sample_internship.id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False

    blocked = client.post(
        "/api/applications",
        headers=auth_headers,
        json={"internship_id": sample_internship.id},
    )
    assert blocked.status_code == 404

    inactive_only = client.get(
        "/api/admin/internships", headers=admin_headers, params={"is_active": "false"}
    ).json()
    assert inactive_only["total"] == 1


def test_delete_internship_removes_its_applications(
    client: TestClient,
    db_session: Session,
    admin_headers: dict[str, str],
    auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    _apply(client, auth_headers, sample_internship.id)

    resp = client.delete(
        f"/api/admin/internships/{sample_internship.id}", headers=admin_headers
    )
    assert resp.status_code == 200

    db_session.expire_all()
    assert db_session.get(Internship, sample_internship.id) is None
    assert db_session.query(Application).count() == 0


def test_internship_not_found(client: TestClient, admin_headers: dict[str, str]) -> None:
    assert (
        client.patch(
            "/api/admin/internships/9999/status",
            headers=admin_headers,
            json={"is_active": False},
        ).status_code
        == 404
    )
    assert (
        client.delete("/api/admin/internships/9999", headers=admin_headers).status_code
        == 404
    )


# ----------------------------- applications ----------------------------- #


def test_list_applications_across_students(
    client: TestClient,
    admin_headers: dict[str, str],
    auth_headers: dict[str, str],
    second_auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    _apply(client, auth_headers, sample_internship.id)
    second_id = _apply(client, second_auth_headers, sample_internship.id)
    client.patch(
        f"/api/applications/{second_id}/status",
        headers=second_auth_headers,
        json={"status": "Rejected"},
    )

    data = client.get("/api/admin/applications", headers=admin_headers).json()
    assert data["total"] == 2
    assert {item["student_name"] for item in data["items"]} == {"Sabila", "Ayesha Khan"}

    rejected = client.get(
        "/api/admin/applications", headers=admin_headers, params={"status": "Rejected"}
    ).json()
    assert rejected["total"] == 1
    assert rejected["items"][0]["student_name"] == "Ayesha Khan"

    by_name = client.get(
        "/api/admin/applications", headers=admin_headers, params={"search": "sabila"}
    ).json()
    assert by_name["total"] == 1

    bad_status = client.get(
        "/api/admin/applications", headers=admin_headers, params={"status": "Bogus"}
    )
    assert bad_status.status_code == 422


# ---------------------------- create_admin CLI ---------------------------- #


def test_create_admin_helper_creates_and_promotes(
    monkeypatch: pytest.MonkeyPatch, db_session: Session, sample_student: Student
) -> None:
    from sqlalchemy.orm import sessionmaker

    from app import create_admin
    from app.security import verify_password

    monkeypatch.setattr(
        create_admin, "SessionLocal", sessionmaker(bind=db_session.get_bind())
    )

    message = create_admin.create_or_promote_admin(
        "New.Admin@University.edu", "New Admin", "LongPassword1"
    )
    assert "created" in message
    created = db_session.query(Student).filter_by(email="new.admin@university.edu").one()
    assert created.role == "admin"
    assert verify_password("LongPassword1", created.password_hash)

    message = create_admin.create_or_promote_admin(sample_student.email, None, None)
    assert "now an administrator" in message
    db_session.expire_all()
    promoted = db_session.get(Student, sample_student.id)
    assert promoted.role == "admin"
    assert verify_password("StrongPass123", promoted.password_hash)  # unchanged


def test_student_registration_preserves_admin_session_and_updates_admin_dashboard(
    client: TestClient,
    admin_user: Student,
    admin_headers: dict[str, str],
) -> None:
    before_overview = client.get("/api/admin/overview", headers=admin_headers)
    assert before_overview.status_code == 200
    assert "no-store" in before_overview.headers.get("cache-control", "")
    initial_students = before_overview.json()["total_students"]

    # Register a new student while sending the admin's active Bearer token
    register_resp = client.post(
        "/api/auth/register",
        headers=admin_headers,
        json={
            "full_name": "Hina Raza",
            "email": "hina.raza@gmail.com",
            "password": "ValidPassword1",
        },
    )
    assert register_resp.status_code == 201
    new_student = register_resp.json()["student"]
    assert new_student["email"] == "hina.raza@gmail.com"
    assert new_student["role"] == "student"

    # Admin session token must remain valid with role="admin"
    me_resp = client.get("/api/auth/me", headers=admin_headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == admin_user.email
    assert me_resp.json()["role"] == "admin"

    # Admin dashboard overview & users list immediately reflect the new student
    after_overview = client.get("/api/admin/overview", headers=admin_headers)
    assert after_overview.status_code == 200
    assert "no-store" in after_overview.headers.get("cache-control", "")
    assert after_overview.json()["total_students"] == initial_students + 1
    assert any(
        s["email"] == "hina.raza@gmail.com"
        for s in after_overview.json()["recent_students"]
    )

    users_resp = client.get("/api/admin/users", headers=admin_headers)
    assert users_resp.status_code == 200
    assert "no-store" in users_resp.headers.get("cache-control", "")
    assert any(u["email"] == "hina.raza@gmail.com" for u in users_resp.json()["items"])

    # The newly registered student still cannot access admin routes
    student_headers = {
        "Authorization": f"Bearer {register_resp.json()['access_token']}"
    }
    assert client.get("/api/admin/overview", headers=student_headers).status_code == 403
    assert client.get("/api/admin/users", headers=student_headers).status_code == 403
