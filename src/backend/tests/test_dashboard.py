"""Tests for the Student Dashboard module."""

from fastapi.testclient import TestClient

from app.models.internship import Internship
from app.models.student import Student


def test_dashboard_metrics_and_status_summary(
    client: TestClient,
    sample_student: Student,
    auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    client.post(
        "/api/skills",
        headers=auth_headers,
        json={"name": "Python", "category": "Programming", "proficiency_level": "Advanced"},
    )
    client.post(
        "/api/skills",
        headers=auth_headers,
        json={"name": "MySQL", "category": "Database", "proficiency_level": "Intermediate"},
    )

    app_resp = client.post(
        "/api/applications",
        headers=auth_headers,
        json={"internship_id": sample_internship.id},
    )
    app_id = app_resp.json()["id"]
    client.patch(
        f"/api/applications/{app_id}/status",
        headers=auth_headers,
        json={"status": "Under Review"},
    )

    dash_resp = client.get("/api/dashboard", headers=auth_headers)
    assert dash_resp.status_code == 200
    data = dash_resp.json()

    assert data["student"]["id"] == sample_student.id
    assert data["total_skills"] == 2
    assert data["available_internships"] == 1
    assert data["total_applications"] == 1
    assert data["status_summary"] == {
        "pending": 0,
        "under_review": 1,
        "accepted": 0,
        "rejected": 0,
    }
    assert len(data["recent_applications"]) == 1
    assert data["recent_applications"][0]["internship"]["title"] == sample_internship.title
    assert data["skills_by_category"] == {"Programming": 1, "Database": 1}


def test_dashboard_cross_student_forbidden(
    client: TestClient,
    second_student: Student,
    auth_headers: dict[str, str],
) -> None:
    resp = client.get(f"/api/dashboard/{second_student.id}", headers=auth_headers)
    assert resp.status_code == 403
