from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class ReferralContact(TimestampMixin, Base):
    """Publicly discovered or user-entered referral contact at a target company."""

    __tablename__ = "referral_contacts"
    __table_args__ = (
        UniqueConstraint(
            "candidate_id",
            "company_name",
            "profile_url",
            name="uq_referral_contact_candidate_company_url",
        ),
        Index("ix_referral_contacts_candidate_id", "candidate_id"),
        Index("ix_referral_contacts_company_name", "company_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True
    )

    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    profile_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    public_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    verification_status: Mapped[str] = mapped_column(
        String(32), default="unverified", nullable=False
    )  # unverified | public_verified | user_verified
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    relevance_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    outreaches: Mapped[List["ReferralOutreach"]] = relationship(
        back_populates="contact", cascade="all, delete-orphan"
    )


class ReferralOutreach(TimestampMixin, Base):
    """Editable referral outreach draft and manual status tracking."""

    __tablename__ = "referral_outreaches"
    __table_args__ = (
        Index("ix_referral_outreaches_candidate_id", "candidate_id"),
        Index("ix_referral_outreaches_contact_id", "contact_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    contact_id: Mapped[int] = mapped_column(
        ForeignKey("referral_contacts.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True
    )

    channel: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="Draft", nullable=False
    )  # Draft | Ready to Send | Sent | Replied | No Response | Closed

    contact: Mapped["ReferralContact"] = relationship(back_populates="outreaches")
