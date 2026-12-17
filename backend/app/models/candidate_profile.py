from typing import List, Optional

from sqlalchemy import Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class CandidateProfile(TimestampMixin, Base):
    """Editable candidate profile and job-search preferences."""

    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    education: Mapped[str] = mapped_column(String(255), nullable=False)
    graduation_year: Mapped[int] = mapped_column(Integer, nullable=False)
    experience_level: Mapped[str] = mapped_column(String(100), nullable=False)

    target_roles: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    employment_types: Mapped[List[str]] = mapped_column(
        JSON, default=list, nullable=False
    )
    preferred_location: Mapped[str] = mapped_column(String(255), nullable=False)
    expected_salary: Mapped[str] = mapped_column(String(100), nullable=False)
    joining_timeline: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
