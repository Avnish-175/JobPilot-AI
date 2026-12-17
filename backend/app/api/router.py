from fastapi import APIRouter

from app.api.routes.analytics import router as analytics_router
from app.api.routes.applications import router as applications_router
from app.api.routes.health import router as health_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.matches import router as matches_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.preparation import router as preparation_router
from app.api.routes.profile import router as profile_router
from app.api.routes.referrals import router as referrals_router
from app.api.routes.resumes import router as resumes_router
from app.api.routes.sources import router as sources_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(profile_router)
api_router.include_router(resumes_router)
api_router.include_router(jobs_router)
api_router.include_router(matches_router)
api_router.include_router(preparation_router)
api_router.include_router(referrals_router)
api_router.include_router(applications_router)
api_router.include_router(notifications_router)
api_router.include_router(analytics_router)
api_router.include_router(sources_router)
