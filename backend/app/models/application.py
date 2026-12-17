from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Application(TimestampMixin, Base):
    """Tracks a candidate's job application preparation and controlled submission."""

    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("candidate_id", "job_id", name="uq_application_candidate_job"),
        Index("ix_applications_candidate_id", "candidate_id"),
        Index("ix_applications_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    tailored_resume_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("tailored_resumes.id", ondelete="SET NULL"), nullable=True
    )
    cover_letter_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("cover_letters.id", ondelete="SET NULL"), nullable=True
    )

    application_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="preparing", nullable=False
    )  # preparing | ready_for_review | paused | submitted | unconfirmed | failed
    confirmation_reference: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    next_follow_up_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    recruiter_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    recruiter_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    interview_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    job: Mapped["Job"] = relationship()

    @property
    def job_title(self) -> Optional[str]:
        return self.job.title if self.job else None

    @property
    def company_name(self) -> Optional[str]:
        return self.job.company_name if self.job else None

    fields: Mapped[List["ApplicationField"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    runs: Mapped[List["AutomationRun"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    proofs: Mapped[List["ApplicationProof"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )
    events: Mapped[List["ApplicationEvent"]] = relationship(
        back_populates="application", cascade="all, delete-orphan", order_by="ApplicationEvent.created_at.desc()"
    )
    notes: Mapped[List["ApplicationNote"]] = relationship(
        back_populates="application", cascade="all, delete-orphan", order_by="ApplicationNote.created_at.desc()"
    )


class ApplicationField(TimestampMixin, Base):
    """Detected form field and its candidate-verified or manual answer."""

    __tablename__ = "application_fields"
    __table_args__ = (Index("ix_application_fields_application_id", "application_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    field_name: Mapped[str] = mapped_column(String(255), nullable=False)
    field_label: Mapped[str] = mapped_column(String(255), nullable=False)
    field_type: Mapped[str] = mapped_column(String(64), default="text", nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mapped_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    value_source: Mapped[str] = mapped_column(
        String(64), default="unmapped", nullable=False
    )  # verified_profile | user_edited | unmapped
    needs_manual_input: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="fields")


class AutomationRun(TimestampMixin, Base):
    """Execution record for a controlled Playwright automation run."""

    __tablename__ = "automation_runs"
    __table_args__ = (Index("ix_automation_runs_application_id", "application_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), default="running", nullable=False
    )  # running | paused | completed | failed
    pause_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    application: Mapped["Application"] = relationship(back_populates="runs")


class ApplicationProof(TimestampMixin, Base):
    """Private screenshot or confirmation artifact stored in storage/application_proofs/."""

    __tablename__ = "application_proofs"
    __table_args__ = (Index("ix_application_proofs_application_id", "application_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    proof_type: Mapped[str] = mapped_column(String(64), nullable=False)
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    application: Mapped["Application"] = relationship(back_populates="proofs")


class ApplicationEvent(TimestampMixin, Base):
    """Chronological activity and status-change timeline for an application."""

    __tablename__ = "application_events"
    __table_args__ = (Index("ix_application_events_application_id", "application_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    previous_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    change_source: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    application: Mapped["Application"] = relationship(back_populates="events")


class ApplicationNote(TimestampMixin, Base):
    """Candidate-authored notes on an application."""

    __tablename__ = "application_notes"
    __table_args__ = (Index("ix_application_notes_application_id", "application_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="notes")
