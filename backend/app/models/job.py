from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Job(TimestampMixin, Base):
    """Normalized job opportunity discovered from an external source."""

    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source_name", "external_source_id", name="uq_job_source_external_id"),
        Index("ix_jobs_source_name", "source_name"),
        Index("ix_jobs_company_name", "company_name"),
        Index("ix_jobs_location", "location"),
        Index("ix_jobs_employment_type", "employment_type"),
        Index("ix_jobs_is_active", "is_active"),
        Index("ix_jobs_normalized_apply_url", "normalized_apply_url"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_source_id: Mapped[str] = mapped_column(String(255), nullable=False)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    responsibilities: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    required_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    employment_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    experience_level: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    work_mode: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    salary_min: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    salary_max: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    salary_currency: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    salary_text: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    eligibility_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    graduation_batch: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    application_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    original_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    application_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    normalized_apply_url: Mapped[str] = mapped_column(String(1000), nullable=False)

    first_discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    raw_metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    saved_entries: Mapped[List["SavedJob"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class JobSearch(TimestampMixin, Base):
    """Reusable search preference configuration."""

    __tablename__ = "job_searches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    keywords: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    locations: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    employment_types: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    experience_levels: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    remote_preference: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    selected_sources: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SavedJob(TimestampMixin, Base):
    """Candidate bookmarked job."""

    __tablename__ = "saved_jobs"
    __table_args__ = (
        UniqueConstraint("candidate_id", "job_id", name="uq_saved_job_candidate_job"),
        Index("ix_saved_jobs_candidate_id", "candidate_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    job: Mapped["Job"] = relationship(back_populates="saved_entries")
