"""Application ORM model tracking student internship applications."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Application(Base):
    """Tracks a student's application to an internship and its review status."""

    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint(
            "student_id", "internship_id", name="uq_student_internship_application"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    internship_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("internships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(30), default="Pending", nullable=False)
    applied_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utc_now, onupdate=_utc_now, nullable=False
    )

    student = relationship("Student", back_populates="applications")
    internship = relationship("Internship", back_populates="applications")
