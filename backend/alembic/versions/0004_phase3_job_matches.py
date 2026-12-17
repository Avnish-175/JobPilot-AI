"""Phase 3: job_matches table

Revision ID: 0004_phase3
Revises: 0003_phase2
Create Date: 2026-12-17
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_phase3"
down_revision: Union[str, None] = "0003_phase2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "job_matches",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("score_breakdown", sa.JSON(), nullable=False),
        sa.Column("matched_skills", sa.JSON(), nullable=False),
        sa.Column("missing_skills", sa.JSON(), nullable=False),
        sa.Column("additional_preferred_skills", sa.JSON(), nullable=False),
        sa.Column("relevant_projects", sa.JSON(), nullable=False),
        sa.Column("relevant_experience", sa.JSON(), nullable=False),
        sa.Column("matching_explanation", sa.Text(), nullable=True),
        sa.Column("matching_method", sa.String(length=100), nullable=False),
        sa.Column("eligibility_status", sa.String(length=64), nullable=False),
        sa.Column("eligibility_reasons", sa.JSON(), nullable=False),
        sa.Column(
            "evaluated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("algorithm_version", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["candidate_id"], ["candidate_profiles.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("candidate_id", "job_id", name="uq_job_match_candidate_job"),
    )
    op.create_index("ix_job_matches_candidate_id", "job_matches", ["candidate_id"])
    op.create_index("ix_job_matches_overall_score", "job_matches", ["overall_score"])
    op.create_index(
        "ix_job_matches_eligibility_status", "job_matches", ["eligibility_status"]
    )


def downgrade() -> None:
    op.drop_index("ix_job_matches_eligibility_status", table_name="job_matches")
    op.drop_index("ix_job_matches_overall_score", table_name="job_matches")
    op.drop_index("ix_job_matches_candidate_id", table_name="job_matches")
    op.drop_table("job_matches")
