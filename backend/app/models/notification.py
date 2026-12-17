from typing import Optional

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Notification(TimestampMixin, Base):
    """Centralized local-first notification with deduplication key."""

    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("candidate_id", "dedupe_key", name="uq_notification_candidate_dedupe"),
        Index("ix_notifications_candidate_id", "candidate_id"),
        Index("ix_notifications_is_read", "is_read"),
        Index("ix_notifications_category", "category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    related_job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True
    )
    related_application_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("applications.id", ondelete="SET NULL"), nullable=True
    )
    action_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(255), nullable=False)


class NotificationPreference(TimestampMixin, Base):
    """Per-candidate notification and scheduling preferences."""

    __tablename__ = "notification_preferences"
    __table_args__ = (
        UniqueConstraint("candidate_id", name="uq_notification_pref_candidate"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    job_alerts_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    application_reminders_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    interview_reminders_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status_changes_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_match_score: Mapped[int] = mapped_column(Integer, default=70, nullable=False)
    discovery_frequency_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    reminder_lead_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
