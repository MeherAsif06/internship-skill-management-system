"""Association model linking students to internships they explicitly searched/discovered."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class StudentInternship(Base):
    """Tracks which internships an individual student has discovered via search."""

    __tablename__ = "student_internships"
    __table_args__ = (
        UniqueConstraint("student_id", "internship_id", name="uq_student_internship_link"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    internship_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("internships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    matched_subcategories: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, nullable=False)

    student = relationship("Student")
    internship = relationship("Internship")
