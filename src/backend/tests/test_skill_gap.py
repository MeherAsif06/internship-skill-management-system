
"""Tests for the Skill Gap Analysis API."""

from fastapi import status

from app.models.skill import Skill
from app.models.student_internship import StudentInternship


def link_internship(db_session, student_id, internship_id):
    """Link an internship to a student's discovered internships."""
    association = StudentInternship(
        student_id=student_id,
        internship_id=internship_id,
    )
    db_session.add(association)
    db_session.commit()


def add_student_skill(db_session, student_id, name):
    """Add a skill to a student's profile."""
    skill = Skill(
        student_id=student_id,
        name=name,
        category="Technical",
        proficiency_level="Intermediate",
    )
    db_session.add(skill)
    db_session.commit()


def test_skill_gap_analysis_success(
    client, db_session, sample_student, sample_internship, auth_headers
):
    """Verify matched skills, missing skills, and percentage."""
    sample_internship.description = (
        "Build applications using FastAPI, SQLAlchemy, Python and Docker."
    )
    db_session.commit()

    link_internship(
        db_session, sample_student.id, sample_internship.id
    )

    add_student_skill(db_session, sample_student.id, "Python")
    add_student_skill(db_session, sample_student.id, "FastAPI")

    response = client.get(
        f"/api/skill-gap/{sample_internship.id}",
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["identified_skills"] == [
        "FastAPI", "SQLAlchemy", "Python", "Docker"
    ]
    assert data["matched_skills"] == ["FastAPI", "Python"]
    assert data["missing_skills"] == ["SQLAlchemy", "Docker"]
    assert data["match_percentage"] == 50.0


def test_skill_gap_analysis_matches_aliases(
    client, db_session, sample_student, sample_internship, auth_headers
):
    """Verify that common skill abbreviations are recognized."""
    sample_internship.description = (
        "Develop applications using JavaScript and Machine Learning."
    )
    db_session.commit()

    link_internship(
        db_session, sample_student.id, sample_internship.id
    )

    add_student_skill(db_session, sample_student.id, "JS")
    add_student_skill(db_session, sample_student.id, "ML")

    response = client.get(
        f"/api/skill-gap/{sample_internship.id}",
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["matched_skills"] == [
        "JavaScript", "Machine Learning"
    ]
    assert data["missing_skills"] == []
    assert data["match_percentage"] == 100.0


def test_skill_gap_analysis_without_student_skills(
    client, db_session, sample_student, sample_internship, auth_headers
):
    """Verify that a student with no saved skills has a zero match."""
    sample_internship.description = "Python and Docker development."
    db_session.commit()

    link_internship(
        db_session, sample_student.id, sample_internship.id
    )

    response = client.get(
        f"/api/skill-gap/{sample_internship.id}",
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["matched_skills"] == []
    assert data["missing_skills"] == ["Python", "Docker"]
    assert data["match_percentage"] == 0.0


def test_skill_gap_analysis_without_recognizable_skills(
    client, db_session, sample_student, sample_internship, auth_headers
):
    """Verify the response when no technical skills are identified."""
    sample_internship.description = (
        "We are looking for a motivated and hardworking intern."
    )
    db_session.commit()

    link_internship(
        db_session, sample_student.id, sample_internship.id
    )

    response = client.get(
        f"/api/skill-gap/{sample_internship.id}",
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_200_OK

    data = response.json()

    assert data["identified_skills"] == []
    assert data["matched_skills"] == []
    assert data["missing_skills"] == []
    assert data["match_percentage"] is None
    assert "No recognizable technical skills" in data["message"]


def test_student_cannot_analyze_another_students_internship(
    client,
    db_session,
    second_student,
    sample_internship,
    second_auth_headers,
):
    """Verify that internship access is restricted to its linked student."""
    response = client.get(
        f"/api/skill-gap/{sample_internship.id}",
        headers=second_auth_headers,
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_skill_gap_analysis_requires_authentication(
    client, sample_internship
):
    """Verify that the endpoint requires student authentication."""
    response = client.get(
        f"/api/skill-gap/{sample_internship.id}"
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_skill_gap_analysis_inactive_internship(
    client, db_session, sample_student, sample_internship, auth_headers
):
    """Verify that inactive internships cannot be analyzed."""
    sample_internship.is_active = False
    db_session.commit()

    link_internship(
        db_session, sample_student.id, sample_internship.id
    )

    response = client.get(
        f"/api/skill-gap/{sample_internship.id}",
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
