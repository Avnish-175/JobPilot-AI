from datetime import datetime, timezone
from math import ceil
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.integrations.base import NormalizedJob
from app.integrations.registry import ACTIVE_ADAPTERS, get_adapter
from app.models.job import Job
from app.repositories.job_repo import JobRepository
from app.schemas.job import (
    DiscoverRequest,
    DiscoverResponse,
    JobFiltersResponse,
    JobListResponse,
    JobResponse,
    JobStatsResponse,
    SourceRunResult,
)
from app.services.candidate_profile_service import CandidateProfileService
from app.utils.job_normalizer import (
    extract_skills_from_text,
    infer_employment_type,
    infer_experience_level,
    infer_work_mode,
    normalize_url,
)


class JobDiscoveryService:
    """Orchestrates multi-source job discovery, normalization, deduplication, and querying."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = JobRepository(db)
        self.profile_service = CandidateProfileService(db)

    async def discover_jobs(self, payload: DiscoverRequest) -> DiscoverResponse:
        source_keys = payload.sources or list(ACTIVE_ADAPTERS.keys())
        results: List[SourceRunResult] = []
        total_fetched = 0
        total_created = 0
        total_updated = 0

        for key in source_keys:
            adapter = get_adapter(key)
            if adapter is None:
                results.append(
                    SourceRunResult(
                        source=key,
                        status="skipped",
                        fetched=0,
                        created=0,
                        updated=0,
                        error="No automated adapter available for this source.",
                    )
                )
                continue

            try:
                normalized_jobs = await adapter.fetch_jobs(
                    query=payload.query,
                    location=payload.location,
                    limit=payload.limit_per_source,
                )
                created = 0
                updated = 0
                for nj in normalized_jobs:
                    is_new = self._upsert_job(nj)
                    if is_new:
                        created += 1
                    else:
                        updated += 1

                total_fetched += len(normalized_jobs)
                total_created += created
                total_updated += updated
                results.append(
                    SourceRunResult(
                        source=key,
                        status="ok",
                        fetched=len(normalized_jobs),
                        created=created,
                        updated=updated,
                    )
                )
            except Exception as exc:
                # A failed write can leave the SQLAlchemy session in a failed transaction.
                self.db.rollback()
                results.append(
                    SourceRunResult(
                        source=key,
                        status="failed",
                        fetched=0,
                        created=0,
                        updated=0,
                        error=str(exc),
                    )
                )

        return DiscoverResponse(
            total_fetched=total_fetched,
            total_created=total_created,
            total_updated=total_updated,
            results=results,
        )

    def _upsert_job(self, nj: NormalizedJob) -> bool:
        norm_url = normalize_url(nj.apply_url)
        existing = self.repo.find_existing(nj.source_key, nj.external_id, norm_url)
        now = datetime.now(timezone.utc)

        employment_type = infer_employment_type(nj.title, nj.employment_type)
        work_mode = infer_work_mode(nj.location, nj.title)
        experience_level = infer_experience_level(nj.title, nj.description)
        skills = extract_skills_from_text(f"{nj.title}\n{nj.description or ''}")

        if existing is None:
            job = Job(
                external_source_id=nj.external_id,
                source_name=nj.source_key,
                company_name=nj.company_name,
                title=nj.title,
                description=nj.description,
                required_skills=skills,
                employment_type=employment_type,
                experience_level=experience_level,
                location=nj.location,
                work_mode=work_mode,
                posted_at=nj.posted_at,
                original_url=nj.apply_url,
                application_url=nj.apply_url,
                normalized_apply_url=norm_url,
                last_verified_at=now,
                is_active=True,
                raw_metadata=nj.raw_payload,
            )
            self.repo.save(job)
            return True

        existing.title = nj.title
        existing.company_name = nj.company_name or existing.company_name
        existing.location = nj.location or existing.location
        existing.description = nj.description or existing.description
        existing.original_url = nj.apply_url or existing.original_url
        existing.application_url = nj.apply_url or existing.application_url
        existing.normalized_apply_url = norm_url or existing.normalized_apply_url
        existing.posted_at = nj.posted_at or existing.posted_at
        existing.raw_metadata = {**(existing.raw_metadata or {}), **(nj.raw_payload or {})}
        if skills:
            existing.required_skills = skills
        existing.employment_type = employment_type or existing.employment_type
        existing.work_mode = work_mode or existing.work_mode
        existing.experience_level = experience_level or existing.experience_level
        existing.last_verified_at = now
        existing.is_active = True
        self.repo.save(existing)
        return False

    def list_jobs(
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
    ) -> JobListResponse:
        profile = self.profile_service.get_or_create_profile()
        saved_ids = self.repo.get_saved_job_ids(profile.id)
        items, total = self.repo.search_jobs(
            q=q,
            location=location,
            company=company,
            source=source,
            employment_type=employment_type,
            experience_level=experience_level,
            work_mode=work_mode,
            active_only=active_only,
            page=page,
            page_size=page_size,
        )
        total_pages = max(1, ceil(total / page_size)) if total else 1
        return JobListResponse(
            items=[self._to_response(j, j.id in saved_ids) for j in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_job(self, job_id: int) -> JobResponse:
        profile = self.profile_service.get_or_create_profile()
        job = self.repo.get_by_id(job_id)
        if job is None:
            raise NotFoundError(f"Job {job_id} not found.")
        saved_ids = self.repo.get_saved_job_ids(profile.id)
        return self._to_response(job, job.id in saved_ids)

    def save_job(self, job_id: int) -> JobResponse:
        profile = self.profile_service.get_or_create_profile()
        job = self.repo.get_by_id(job_id)
        if job is None:
            raise NotFoundError(f"Job {job_id} not found.")
        self.repo.save_job_for_candidate(profile.id, job_id)
        return self._to_response(job, True)

    def unsave_job(self, job_id: int) -> None:
        profile = self.profile_service.get_or_create_profile()
        self.repo.unsave_job_for_candidate(profile.id, job_id)

    def list_saved_jobs(self) -> List[JobResponse]:
        profile = self.profile_service.get_or_create_profile()
        jobs = self.repo.list_saved_jobs(profile.id)
        return [self._to_response(j, True) for j in jobs]

    def get_stats(self) -> JobStatsResponse:
        profile = self.profile_service.get_or_create_profile()
        return JobStatsResponse(**self.repo.get_stats(profile.id))

    def get_filters(self) -> JobFiltersResponse:
        return JobFiltersResponse(**self.repo.get_distinct_filters())

    @staticmethod
    def _to_response(job: Job, is_saved: bool) -> JobResponse:
        data = JobResponse.model_validate(job)
        data.is_saved = is_saved
        return data
