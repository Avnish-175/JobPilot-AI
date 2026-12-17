from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.candidate_details import (
        CandidateCertification,
        CandidateEducation,
        CandidateExperience,
        CandidateProject,
        CandidateSkill,
    )
    from app.models.resume import Resume


class CandidateProfile(TimestampMixin, Base):
    """Editable candidate profile and job-search preferences."""

    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    github_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    portfolio_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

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

    resumes: Mapped[List["Resume"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="Resume.created_at.desc()",
    )
    educations: Mapped[List["CandidateEducation"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="CandidateEducation.id.asc()",
    )
    skills: Mapped[List["CandidateSkill"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="CandidateSkill.id.asc()",
    )
    projects: Mapped[List["CandidateProject"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="CandidateProject.id.asc()",
    )
    experiences: Mapped[List["CandidateExperience"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="CandidateExperience.id.asc()",
    )
    certifications: Mapped[List["CandidateCertification"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="CandidateCertification.id.asc()",
    )
