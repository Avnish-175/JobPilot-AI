from typing import List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.job import Job
from app.models.job_match import JobMatch


class JobMatchRepository:
    """Data access layer for JobMatch."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_candidate_and_job(
        self, candidate_id: int, job_id: int
    ) -> Optional[JobMatch]:
        stmt = (
            select(JobMatch)
            .options(joinedload(JobMatch.job))
            .where(JobMatch.candidate_id == candidate_id, JobMatch.job_id == job_id)
        )
        return self.db.scalar(stmt)

    def save(self, match: JobMatch) -> JobMatch:
        self.db.add(match)
        self.db.commit()
        self.db.refresh(match)
        return match

    def list_matches(
        self,
        *,
        candidate_id: int,
        min_score: Optional[float] = None,
        eligibility_status: Optional[str] = None,
        employment_type: Optional[str] = None,
        work_mode: Optional[str] = None,
        location: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[JobMatch], int]:
        stmt = (
            select(JobMatch)
            .join(Job, Job.id == JobMatch.job_id)
            .options(joinedload(JobMatch.job))
            .where(JobMatch.candidate_id == candidate_id, Job.is_active.is_(True))
        )
        count_stmt = (
            select(func.count(JobMatch.id))
            .join(Job, Job.id == JobMatch.job_id)
            .where(JobMatch.candidate_id == candidate_id, Job.is_active.is_(True))
        )

        conditions = []
        if min_score is not None:
            conditions.append(JobMatch.overall_score >= min_score)
        if eligibility_status:
            conditions.append(JobMatch.eligibility_status == eligibility_status)
        if employment_type:
            conditions.append(Job.employment_type == employment_type)
        if work_mode:
            conditions.append(Job.work_mode == work_mode)
        if location:
            conditions.append(Job.location.ilike(f"%{location.strip()}%"))

        if conditions:
            stmt = stmt.where(*conditions)
            count_stmt = count_stmt.where(*conditions)

        total = self.db.scalar(count_stmt) or 0
        stmt = (
            stmt.order_by(JobMatch.overall_score.desc(), JobMatch.evaluated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

    def get_stats(self, candidate_id: int) -> dict:
        base = select(func.count(JobMatch.id)).where(JobMatch.candidate_id == candidate_id)
        total = self.db.scalar(base) or 0
        highly = (
            self.db.scalar(base.where(JobMatch.overall_score >= 70.0)) or 0
        )
        eligible = (
            self.db.scalar(base.where(JobMatch.eligibility_status == "Eligible")) or 0
        )
        potentially = (
            self.db.scalar(
                base.where(JobMatch.eligibility_status == "Potentially Eligible")
            )
            or 0
        )
        unknown = (
            self.db.scalar(
                base.where(
                    JobMatch.eligibility_status == "Unknown / Insufficient Information"
                )
            )
            or 0
        )
        return {
            "total_matched_jobs": total,
            "highly_matched_jobs": highly,
            "eligible_jobs": eligible,
            "potentially_eligible_jobs": potentially,
            "unknown_eligibility_jobs": unknown,
        }
