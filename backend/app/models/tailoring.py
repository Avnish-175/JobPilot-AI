from typing import Any, Dict, List, Optional

from sqlalchemy import ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class TailoredResume(TimestampMixin, Base):
    """Job-specific tailored resume version without modifying the original resume."""

    __tablename__ = "tailored_resumes"
    __table_args__ = (
        Index("ix_tailored_resumes_candidate_id", "candidate_id"),
        Index("ix_tailored_resumes_job_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    original_resume_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    generation_method: Mapped[str] = mapped_column(String(64), nullable=False)

    content_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    added_keywords: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    selected_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    change_explanations: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    job = relationship("Job")


class CoverLetter(TimestampMixin, Base):
    """Job-specific cover letter generated from verified candidate data."""

    __tablename__ = "cover_letters"
    __table_args__ = (
        Index("ix_cover_letters_candidate_id", "candidate_id"),
        Index("ix_cover_letters_job_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    generation_method: Mapped[str] = mapped_column(String(64), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    job = relationship("Job")


class GeneratedDocument(TimestampMixin, Base):
    """Private local PDF/DOCX file metadata for tailored resumes and cover letters."""

    __tablename__ = "generated_documents"
    __table_args__ = (
        Index("ix_generated_documents_candidate_id", "candidate_id"),
        Index("ix_generated_documents_job_id", "job_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    document_type: Mapped[str] = mapped_column(String(32), nullable=False)  # tailored_resume | cover_letter
    source_record_id: Mapped[int] = mapped_column(Integer, nullable=False)
    file_format: Mapped[str] = mapped_column(String(10), nullable=False)  # pdf | docx
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
