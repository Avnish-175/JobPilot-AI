from datetime import datetime, timezone
from math import ceil
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.job import Job
from app.models.job_match import JobMatch
from app.repositories.job_match_repo import JobMatchRepository
from app.schemas.job_match import (
    JobMatchListResponse,
    JobMatchResponse,
    MatchGenerateResponse,
    MatchStatsResponse,
)
from app.services.candidate_profile_service import CandidateProfileService
from app.services.eligibility_engine import evaluate_eligibility
from app.services.matching_engine import evaluate_match


class JobMatchService:
    """Orchestrates batch matching, eligibility evaluation, and querying."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = JobMatchRepository(db)
        self.profile_service = CandidateProfileService(db)

    def generate_matches(self, batch_limit: int = 100) -> MatchGenerateResponse:
        profile = self.profile_service.get_or_create_profile()
        educations = self.profile_service.list_education()
        skills = [s.name for s in self.profile_service.list_skills() if s.is_verified]
        projects = self.profile_service.list_projects()
        experiences = self.profile_service.list_experience()

        jobs = list(
            self.db.scalars(
                select(Job)
                .where(Job.is_active.is_(True))
                .order_by(Job.first_discovered_at.desc())
                .limit(batch_limit)
            ).all()
        )

        created = 0
        updated = 0
        now = datetime.now(timezone.utc)

        for job in jobs:
            match_eval = evaluate_match(
                candidate_profile=profile,
                verified_skills=skills,
                educations=educations,
                projects=projects,
                experiences=experiences,
                job=job,
            )
            elig_eval = evaluate_eligibility(
                candidate_profile=profile,
                educations=educations,
                experiences=experiences,
                job=job,
            )

            existing = self.repo.get_by_candidate_and_job(profile.id, job.id)
            if existing is None:
                record = JobMatch(
                    candidate_id=profile.id,
                    job_id=job.id,
                    overall_score=match_eval.overall_score,
                    score_breakdown=match_eval.score_breakdown,
                    matched_skills=match_eval.matched_skills,
                    missing_skills=match_eval.missing_skills,
                    additional_preferred_skills=match_eval.additional_preferred_skills,
                    relevant_projects=match_eval.relevant_projects,
                    relevant_experience=match_eval.relevant_experience,
                    matching_explanation=match_eval.matching_explanation,
                    matching_method=match_eval.matching_method,
                    eligibility_status=elig_eval.status,
                    eligibility_reasons=elig_eval.reasons,
                    evaluated_at=now,
                    algorithm_version="1.0.0",
                )
                self.repo.save(record)
                created += 1
            else:
                existing.overall_score = match_eval.overall_score
                existing.score_breakdown = match_eval.score_breakdown
                existing.matched_skills = match_eval.matched_skills
                existing.missing_skills = match_eval.missing_skills
                existing.additional_preferred_skills = match_eval.additional_preferred_skills
                existing.relevant_projects = match_eval.relevant_projects
                existing.relevant_experience = match_eval.relevant_experience
                existing.matching_explanation = match_eval.matching_explanation
                existing.matching_method = match_eval.matching_method
                existing.eligibility_status = elig_eval.status
                existing.eligibility_reasons = elig_eval.reasons
                existing.evaluated_at = now
                self.repo.save(existing)
                updated += 1

        return MatchGenerateResponse(
            evaluated_count=len(jobs),
            created_count=created,
            updated_count=updated,
        )

    def list_matches(
        self,
        *,
        min_score: Optional[float] = None,
        eligibility_status: Optional[str] = None,
        employment_type: Optional[str] = None,
        work_mode: Optional[str] = None,
        location: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> JobMatchListResponse:
        profile = self.profile_service.get_or_create_profile()
        items, total = self.repo.list_matches(
            candidate_id=profile.id,
            min_score=min_score,
            eligibility_status=eligibility_status,
            employment_type=employment_type,
            work_mode=work_mode,
            location=location,
            page=page,
            page_size=page_size,
        )
        total_pages = max(1, ceil(total / page_size)) if total else 1
        return JobMatchListResponse(
            items=[self._to_response(m) for m in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_job_match(self, job_id: int) -> JobMatchResponse:
        profile = self.profile_service.get_or_create_profile()
        match = self.repo.get_by_candidate_and_job(profile.id, job_id)
        if match is None:
            raise NotFoundError(f"Match analysis for job {job_id} not found.")
        return self._to_response(match)

    def get_stats(self) -> MatchStatsResponse:
        profile = self.profile_service.get_or_create_profile()
        return MatchStatsResponse(**self.repo.get_stats(profile.id))

    @staticmethod
    def _to_response(match: JobMatch) -> JobMatchResponse:
        res = JobMatchResponse.model_validate(match)
        if match.job:
            res.job_title = match.job.title
            res.company_name = match.job.company_name
            res.location = match.job.location
            res.employment_type = match.job.employment_type
            res.work_mode = match.job.work_mode
            res.source_name = match.job.source_name
            res.application_url = match.job.application_url
        return res
