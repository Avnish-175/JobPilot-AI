"""Phase 5: referral_contacts and referral_outreaches

Revision ID: 0006_phase5
Revises: 0005_phase4
Create Date: 2026-12-17
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_phase5"
down_revision: Union[str, None] = "0005_phase4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "referral_contacts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=True),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("department", sa.String(length=150), nullable=True),
        sa.Column("profile_url", sa.String(length=1000), nullable=False),
        sa.Column("public_email", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=1000), nullable=False),
        sa.Column("discovered_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("relevance_score", sa.Float(), nullable=False),
        sa.Column("relevance_explanation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidate_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("candidate_id", "company_name", "profile_url", name="uq_referral_contact_candidate_company_url"),
    )
    op.create_index("ix_referral_contacts_candidate_id", "referral_contacts", ["candidate_id"])
    op.create_index("ix_referral_contacts_company_name", "referral_contacts", ["company_name"])

    op.create_table(
        "referral_outreaches",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("contact_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=True),
        sa.Column("channel", sa.String(length=64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidate_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["contact_id"], ["referral_contacts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_referral_outreaches_candidate_id", "referral_outreaches", ["candidate_id"])
    op.create_index("ix_referral_outreaches_contact_id", "referral_outreaches", ["contact_id"])


def downgrade() -> None:
    op.drop_index("ix_referral_outreaches_contact_id", table_name="referral_outreaches")
    op.drop_index("ix_referral_outreaches_candidate_id", table_name="referral_outreaches")
    op.drop_table("referral_outreaches")
    op.drop_index("ix_referral_contacts_company_name", table_name="referral_contacts")
    op.drop_index("ix_referral_contacts_candidate_id", table_name="referral_contacts")
    op.drop_table("referral_contacts")
