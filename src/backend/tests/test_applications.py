"""Tests for the Internship Application Tracking module."""

from fastapi.testclient import TestClient

from app.models.internship import Internship


def test_application_lifecycle(
    client: TestClient,
    auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    apply_resp = client.post(
        "/api/applications",
        headers=auth_headers,
        json={
            "internship_id": sample_internship.id,
            "notes": "Submitted resume and portfolio.",
        },
    )
    assert apply_resp.status_code == 201
    created = apply_resp.json()
    assert created["status"] == "Pending"
    assert created["applied_at"] is not None
    assert created["internship"]["title"] == sample_internship.title

    app_id = created["id"]

    dup_resp = client.post(
        "/api/applications",
        headers=auth_headers,
        json={"internship_id": sample_internship.id},
    )
    assert dup_resp.status_code == 409

    for next_status in ("Under Review", "Accepted"):
        patch_resp = client.patch(
            f"/api/applications/{app_id}/status",
            headers=auth_headers,
            json={"status": next_status},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["status"] == next_status

    history_resp = client.get("/api/applications", headers=auth_headers)
    assert history_resp.status_code == 200
    history = history_resp.json()
    assert len(history) == 1
    assert history[0]["status"] == "Accepted"


def test_invalid_application_status_rejected(
    client: TestClient,
    auth_headers: dict[str, str],
    sample_internship: Internship,
) -> None:
    create_resp = client.post(
        "/api/applications",
        headers=auth_headers,
        json={"internship_id": sample_internship.id},
    )
    app_id = create_resp.json()["id"]

    bad_status = client.patch(
        f"/api/applications/{app_id}/status",
        headers=auth_headers,
        json={"status": "Hired"},
    )
    assert bad_status.status_code == 422
