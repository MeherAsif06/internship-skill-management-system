"""Database initializer (no fake internships or hardcoded demo users)."""

from sqlalchemy.orm import Session

from app.database import SessionLocal, init_db


def seed_sample_data(_db: Session) -> dict[str, int]:
    """Keep initialization clean without inserting fake internships."""
    return {"students": 0, "skills": 0, "internships": 0, "applications": 0}


def main() -> None:
    """Create database tables if they do not exist."""
    init_db()
    with SessionLocal() as db:
        seed_sample_data(db)
    print("Database tables verified cleanly.")


if __name__ == "__main__":
    main()
