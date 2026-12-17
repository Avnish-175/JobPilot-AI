from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    DateTime,
    Float,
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


class JobMatch(TimestampMixin, Base):
    """Stores AI match score breakdown and separate eligibility evaluation per candidate & job."""

    __tablename__ = "job_matches"
    __table_args__ = (
        UniqueConstraint("candidate_id", "job_id", name="uq_job_match_candidate_job"),
        Index("ix_job_matches_candidate_id", "candidate_id"),
        Index("ix_job_matches_overall_score", "overall_score"),
        Index("ix_job_matches_eligibility_status", "eligibility_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )

    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    score_breakdown: Mapped[Dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)

    matched_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    missing_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    additional_preferred_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    relevant_projects: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    relevant_experience: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    matching_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    matching_method: Mapped[str] = mapped_column(String(100), nullable=False)

    eligibility_status: Mapped[str] = mapped_column(String(64), nullable=False)
    eligibility_reasons: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )

    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    algorithm_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)

    job = relationship("Job")
