from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.job import Job, SavedJob
from app.models.job_match import JobMatch
from app.services.candidate_profile_service import CandidateProfileService


class AnalyticsService:
    """SQL-aggregated analytics for jobs, matches, and applications."""

    def __init__(self, db: Session):
        self.db = db
        self.profile_service = CandidateProfileService(db)

    @staticmethod
    def _cutoff(range_key: str) -> Optional[datetime]:
        now = datetime.now(timezone.utc)
        if range_key == "7d":
            return now - timedelta(days=7)
        if range_key == "30d":
            return now - timedelta(days=30)
        if range_key == "90d":
            return now - timedelta(days=90)
        return None

    def get_jobs_analytics(self, range_key: str = "all") -> Dict[str, Any]:
        profile = self.profile_service.get_or_create_profile()
        cutoff = self._cutoff(range_key)

        base = select(func.count(Job.id))
        if cutoff:
            base = base.where(Job.first_discovered_at >= cutoff)
        total_jobs = self.db.scalar(base) or 0

        saved_jobs = (
            self.db.scalar(
                select(func.count(SavedJob.id)).where(SavedJob.candidate_id == profile.id)
            )
            or 0
        )

        def _group_by(col) -> List[Dict[str, Any]]:
            stmt = select(col, func.count(Job.id)).group_by(col)
            if cutoff:
                stmt = stmt.where(Job.first_discovered_at >= cutoff)
            return [
                {"name": name or "Unspecified", "count": count}
                for name, count in self.db.execute(stmt).all()
            ]

        return {
            "total_jobs": total_jobs,
            "saved_jobs": saved_jobs,
            "by_source": _group_by(Job.source_name),
            "by_employment_type": _group_by(Job.employment_type),
            "by_work_mode": _group_by(Job.work_mode),
        }

    def get_matches_analytics(self, range_key: str = "all") -> Dict[str, Any]:
        profile = self.profile_service.get_or_create_profile()
        cutoff = self._cutoff(range_key)

        conds = [JobMatch.candidate_id == profile.id]
        if cutoff:
            conds.append(JobMatch.evaluated_at >= cutoff)

        total_matches = self.db.scalar(select(func.count(JobMatch.id)).where(*conds)) or 0
        avg_score = self.db.scalar(select(func.avg(JobMatch.overall_score)).where(*conds))
        high_matches = (
            self.db.scalar(
                select(func.count(JobMatch.id)).where(*conds, JobMatch.overall_score >= 70.0)
            )
            or 0
        )

        elig_stmt = (
            select(JobMatch.eligibility_status, func.count(JobMatch.id))
            .where(*conds)
            .group_by(JobMatch.eligibility_status)
        )
        eligibility_distribution = [
            {"name": status, "count": count}
            for status, count in self.db.execute(elig_stmt).all()
        ]

        return {
            "total_matches": total_matches,
            "average_score": round(float(avg_score), 1) if avg_score is not None else None,
            "high_matches": high_matches,
            "eligibility_distribution": eligibility_distribution,
        }

    def get_applications_analytics(self, range_key: str = "all") -> Dict[str, Any]:
        profile = self.profile_service.get_or_create_profile()
        cutoff = self._cutoff(range_key)

        conds = [Application.candidate_id == profile.id]
        if cutoff:
            conds.append(Application.created_at >= cutoff)

        total_applications = self.db.scalar(select(func.count(Application.id)).where(*conds)) or 0
        status_stmt = (
            select(Application.status, func.count(Application.id))
            .where(*conds)
            .group_by(Application.status)
        )
        by_status = [
            {"name": status, "count": count}
            for status, count in self.db.execute(status_stmt).all()
        ]

        upcoming_follow_ups = (
            self.db.scalar(
                select(func.count(Application.id)).where(
                    Application.candidate_id == profile.id,
                    Application.next_follow_up_at.isnot(None),
                )
            )
            or 0
        )

        return {
            "total_applications": total_applications,
            "by_status": by_status,
            "upcoming_follow_ups": upcoming_follow_ups,
        }

    def get_overview(self, range_key: str = "all") -> Dict[str, Any]:
        return {
            "range": range_key,
            "jobs": self.get_jobs_analytics(range_key),
            "matches": self.get_matches_analytics(range_key),
            "applications": self.get_applications_analytics(range_key),
        }
