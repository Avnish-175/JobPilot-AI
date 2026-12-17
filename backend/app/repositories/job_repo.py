from datetime import datetime
from typing import List, Optional, Set, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.job import Job, SavedJob


class JobRepository:
    """Data access layer for Job and SavedJob."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, job_id: int) -> Optional[Job]:
        return self.db.get(Job, job_id)

    def find_existing(
        self, source_name: str, external_source_id: str, normalized_apply_url: str
    ) -> Optional[Job]:
        stmt = select(Job).where(
            or_(
                (Job.source_name == source_name)
                & (Job.external_source_id == external_source_id),
                Job.normalized_apply_url == normalized_apply_url,
            )
        ).limit(1)
        return self.db.scalar(stmt)

    def save(self, job: Job) -> Job:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def search_jobs(
        self,
        *,
        q: Optional[str] = None,
        location: Optional[str] = None,
        company: Optional[str] = None,
        source: Optional[str] = None,
        employment_type: Optional[str] = None,
        experience_level: Optional[str] = None,
        work_mode: Optional[str] = None,
        active_only: bool = True,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Job], int]:
        stmt = select(Job)
        count_stmt = select(func.count(Job.id))

        conditions = []
        if active_only:
            conditions.append(Job.is_active.is_(True))
        if q:
            like = f"%{q.strip()}%"
            conditions.append(
                or_(
                    Job.title.ilike(like),
                    Job.company_name.ilike(like),
                    Job.description.ilike(like),
                )
            )
        if location:
            conditions.append(Job.location.ilike(f"%{location.strip()}%"))
        if company:
            conditions.append(Job.company_name.ilike(f"%{company.strip()}%"))
        if source:
            conditions.append(Job.source_name == source)
        if employment_type:
            conditions.append(Job.employment_type == employment_type)
        if experience_level:
            conditions.append(Job.experience_level == experience_level)
        if work_mode:
            conditions.append(Job.work_mode == work_mode)

        if conditions:
            stmt = stmt.where(*conditions)
            count_stmt = count_stmt.where(*conditions)

        total = self.db.scalar(count_stmt) or 0
        stmt = (
            stmt.order_by(Job.posted_at.desc().nullslast(), Job.first_discovered_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

    def get_saved_job_ids(self, candidate_id: int) -> Set[int]:
        stmt = select(SavedJob.job_id).where(SavedJob.candidate_id == candidate_id)
        return set(self.db.scalars(stmt).all())

    def list_saved_jobs(self, candidate_id: int) -> List[Job]:
        stmt = (
            select(Job)
            .join(SavedJob, SavedJob.job_id == Job.id)
            .where(SavedJob.candidate_id == candidate_id)
            .order_by(SavedJob.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def save_job_for_candidate(self, candidate_id: int, job_id: int) -> SavedJob:
        stmt = select(SavedJob).where(
            SavedJob.candidate_id == candidate_id,
            SavedJob.job_id == job_id,
        )
        existing = self.db.scalar(stmt)
        if existing:
            return existing
        saved = SavedJob(candidate_id=candidate_id, job_id=job_id)
        self.db.add(saved)
        self.db.commit()
        self.db.refresh(saved)
        return saved

    def unsave_job_for_candidate(self, candidate_id: int, job_id: int) -> None:
        stmt = select(SavedJob).where(
            SavedJob.candidate_id == candidate_id,
            SavedJob.job_id == job_id,
        )
        existing = self.db.scalar(stmt)
        if existing:
            self.db.delete(existing)
            self.db.commit()

    def get_stats(self, candidate_id: int) -> dict:
        total = self.db.scalar(select(func.count(Job.id))) or 0
        active = self.db.scalar(select(func.count(Job.id)).where(Job.is_active.is_(True))) or 0
        saved = (
            self.db.scalar(
                select(func.count(SavedJob.id)).where(SavedJob.candidate_id == candidate_id)
            )
            or 0
        )
        last_refreshed: Optional[datetime] = self.db.scalar(select(func.max(Job.last_verified_at)))
        return {
            "total_jobs": total,
            "active_jobs": active,
            "saved_jobs": saved,
            "last_refreshed_at": last_refreshed,
        }

    def get_distinct_filters(self) -> dict:
        def _distinct(col) -> List[str]:
            rows = self.db.scalars(
                select(col).where(col.isnot(None)).distinct().order_by(col.asc())
            ).all()
            return [r for r in rows if r]

        return {
            "sources": _distinct(Job.source_name),
            "employment_types": _distinct(Job.employment_type),
            "experience_levels": _distinct(Job.experience_level),
            "work_modes": _distinct(Job.work_mode),
            "locations": _distinct(Job.location),
            "companies": _distinct(Job.company_name),
        }
