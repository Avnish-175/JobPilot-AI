from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def get_overview(
    range: str = Query(default="all", pattern="^(7d|30d|90d|all)$"),
    db: Session = Depends(get_db),
) -> dict:
    return AnalyticsService(db).get_overview(range)


@router.get("/jobs")
def get_jobs_analytics(
    range: str = Query(default="all", pattern="^(7d|30d|90d|all)$"),
    db: Session = Depends(get_db),
) -> dict:
    return AnalyticsService(db).get_jobs_analytics(range)


@router.get("/matches")
def get_matches_analytics(
    range: str = Query(default="all", pattern="^(7d|30d|90d|all)$"),
    db: Session = Depends(get_db),
) -> dict:
    return AnalyticsService(db).get_matches_analytics(range)


@router.get("/applications")
def get_applications_analytics(
    range: str = Query(default="all", pattern="^(7d|30d|90d|all)$"),
    db: Session = Depends(get_db),
) -> dict:
    return AnalyticsService(db).get_applications_analytics(range)
