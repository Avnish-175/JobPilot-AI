from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.job_match import (
    JobMatchListResponse,
    JobMatchResponse,
    MatchGenerateResponse,
    MatchStatsResponse,
)
from app.services.job_match_service import JobMatchService

router = APIRouter(prefix="/matches", tags=["AI Matches"])


@router.post("/generate", response_model=MatchGenerateResponse)
def generate_matches(
    batch_limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> MatchGenerateResponse:
    return JobMatchService(db).generate_matches(batch_limit=batch_limit)


@router.post("/refresh", response_model=MatchGenerateResponse)
def refresh_matches(
    batch_limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> MatchGenerateResponse:
    return JobMatchService(db).generate_matches(batch_limit=batch_limit)


@router.get("", response_model=JobMatchListResponse)
def list_matches(
    min_score: Optional[float] = Query(default=None, ge=0, le=100),
    eligibility_status: Optional[str] = None,
    employment_type: Optional[str] = None,
    work_mode: Optional[str] = None,
    location: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> JobMatchListResponse:
    return JobMatchService(db).list_matches(
        min_score=min_score,
        eligibility_status=eligibility_status,
        employment_type=employment_type,
        work_mode=work_mode,
        location=location,
        page=page,
        page_size=page_size,
    )


@router.get("/stats", response_model=MatchStatsResponse)
def get_match_stats(db: Session = Depends(get_db)) -> MatchStatsResponse:
    return JobMatchService(db).get_stats()


@router.get("/{job_id}", response_model=JobMatchResponse)
def get_job_match(job_id: int, db: Session = Depends(get_db)) -> JobMatchResponse:
    return JobMatchService(db).get_job_match(job_id)
