"""SQLAlchemy database engine, session management, and initialization."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base shared by all ORM models."""


def _build_engine():
    settings = get_settings()
    url = settings.effective_database_url

    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
        )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=3600,
        echo=False,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and close it reliably."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine=None) -> None:
    """Create all declared tables if they do not already exist."""
    import app.models  # noqa: F401 - ensures models are registered on Base.metadata

    Base.metadata.create_all(bind=target_engine or engine)


def check_database_connection(target_engine=None) -> tuple[bool, str]:
    """Verify connectivity to the configured database."""
    active_engine = target_engine or engine
    try:
        with active_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Database connection successful."
    except Exception as exc:  # pragma: no cover - depends on external MySQL server
        return False, str(exc)
