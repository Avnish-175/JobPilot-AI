"""Phase 7: application tracking extensions, events, and notes

Revision ID: 0008_phase7
Revises: 0007_phase6
Create Date: 2026-12-17
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0008_phase7"
down_revision: Union[str, None] = "0007_phase6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("next_follow_up_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("applications", sa.Column("recruiter_name", sa.String(length=150), nullable=True))
    op.add_column("applications", sa.Column("recruiter_email", sa.String(length=255), nullable=True))
    op.add_column("applications", sa.Column("interview_date", sa.DateTime(timezone=True), nullable=True))

    op.add_column("application_proofs", sa.Column("original_filename", sa.String(length=255), nullable=True))
    op.add_column("application_proofs", sa.Column("file_size", sa.Integer(), nullable=True))
    op.add_column("application_proofs", sa.Column("mime_type", sa.String(length=120), nullable=True))

    op.create_table(
        "application_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("change_source", sa.String(length=32), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_application_events_application_id", "application_events", ["application_id"])

    op.create_table(
        "application_notes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidate_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_application_notes_application_id", "application_notes", ["application_id"])


def downgrade() -> None:
    op.drop_index("ix_application_notes_application_id", table_name="application_notes")
    op.drop_table("application_notes")
    op.drop_index("ix_application_events_application_id", table_name="application_events")
    op.drop_table("application_events")
    op.drop_column("application_proofs", "mime_type")
    op.drop_column("application_proofs", "file_size")
    op.drop_column("application_proofs", "original_filename")
    op.drop_column("applications", "interview_date")
    op.drop_column("applications", "recruiter_email")
    op.drop_column("applications", "recruiter_name")
    op.drop_column("applications", "next_follow_up_at")
