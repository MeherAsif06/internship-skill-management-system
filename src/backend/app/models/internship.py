"""Internship ORM model storing scraped and posted internship opportunities."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Internship(Base):
    """Represents an internship opportunity collected via scraper or company posts."""

    __tablename__ = "internships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    company: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    application_url: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    source_name: Mapped[str] = mapped_column(String(100), default="manual", nullable=False)
    # Optional comma-separated skill tags reserved for Meher's Skill Gap Analysis
    required_skills: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Reserved for Kashaf's Admin Management module
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    scraped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utc_now, onupdate=_utc_now, nullable=False
    )

    applications = relationship(
        "Application", back_populates="internship", cascade="all, delete-orphan"
    )
