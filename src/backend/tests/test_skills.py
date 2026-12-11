"""Tests for the Skill Management module."""

from fastapi.testclient import TestClient

from app.models.student import Student


def test_skill_crud_lifecycle(
    client: TestClient, sample_student: Student, auth_headers: dict[str, str]
) -> None:
    create_resp = client.post(
        "/api/skills",
        headers=auth_headers,
        json={
            "name": "Python",
            "category": "Programming",
            "proficiency_level": "Advanced",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["name"] == "Python"
    assert created["category"] == "Programming"
    assert created["proficiency_level"] == "Advanced"
    assert created["student_id"] == sample_student.id

    skill_id = created["id"]

    list_resp = client.get("/api/skills", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    update_resp = client.put(
        f"/api/skills/{skill_id}",
        headers=auth_headers,
        json={"proficiency_level": "Expert", "category": "Backend"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["proficiency_level"] == "Expert"
    assert update_resp.json()["category"] == "Backend"

    delete_resp = client.delete(f"/api/skills/{skill_id}", headers=auth_headers)
    assert delete_resp.status_code == 200

    get_resp = client.get(f"/api/skills/{skill_id}", headers=auth_headers)
    assert get_resp.status_code == 404


def test_duplicate_skill_rejected(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    payload = {
        "name": "FastAPI",
        "category": "Backend",
        "proficiency_level": "Intermediate",
    }
    first = client.post("/api/skills", headers=auth_headers, json=payload)
    assert first.status_code == 201

    duplicate = client.post(
        "/api/skills",
        headers=auth_headers,
        json={**payload, "name": "fastapi"},
    )
    assert duplicate.status_code == 409


def test_invalid_skill_input_rejected(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    bad_level = client.post(
        "/api/skills",
        headers=auth_headers,
        json={
            "name": "React",
            "category": "Frontend",
            "proficiency_level": "Master",
        },
    )
    assert bad_level.status_code == 422

    blank_name = client.post(
        "/api/skills",
        headers=auth_headers,
        json={
            "name": "   ",
            "category": "Frontend",
            "proficiency_level": "Beginner",
        },
    )
    assert blank_name.status_code == 422
