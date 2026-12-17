from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.integrations.registry import list_registered_sources
from app.schemas.job import (
    DiscoverRequest,
    DiscoverResponse,
    JobFiltersResponse,
    JobListResponse,
    JobResponse,
    JobStatsResponse,
)
from app.services.job_discovery_service import JobDiscoveryService

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("", response_model=JobListResponse)
def list_jobs(
    q: Optional[str] = None,
    location: Optional[str] = None,
    company: Optional[str] = None,
    source: Optional[str] = None,
    employment_type: Optional[str] = None,
    experience_level: Optional[str] = None,
    work_mode: Optional[str] = None,
    active_only: bool = True,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> JobListResponse:
    return JobDiscoveryService(db).list_jobs(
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


@router.get("/sources")
def get_job_sources() -> dict:
    return {"sources": list_registered_sources()}


@router.get("/stats", response_model=JobStatsResponse)
def get_job_stats(db: Session = Depends(get_db)) -> JobStatsResponse:
    return JobDiscoveryService(db).get_stats()


@router.get("/filters", response_model=JobFiltersResponse)
def get_job_filters(db: Session = Depends(get_db)) -> JobFiltersResponse:
    return JobDiscoveryService(db).get_filters()


@router.get("/saved", response_model=List[JobResponse])
def list_saved_jobs(db: Session = Depends(get_db)) -> List[JobResponse]:
    return JobDiscoveryService(db).list_saved_jobs()


@router.post("/discover", response_model=DiscoverResponse)
async def discover_jobs(
    payload: DiscoverRequest,
    db: Session = Depends(get_db),
) -> DiscoverResponse:
    return await JobDiscoveryService(db).discover_jobs(payload)


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)) -> JobResponse:
    return JobDiscoveryService(db).get_job(job_id)


@router.post("/{job_id}/save", response_model=JobResponse)
def save_job(job_id: int, db: Session = Depends(get_db)) -> JobResponse:
    return JobDiscoveryService(db).save_job(job_id)


@router.delete("/{job_id}/save", status_code=status.HTTP_204_NO_CONTENT)
def unsave_job(job_id: int, db: Session = Depends(get_db)) -> None:
    JobDiscoveryService(db).unsave_job(job_id)
