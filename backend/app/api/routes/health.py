from fastapi import APIRouter

from app.config import get_settings
from app.core.database import check_database_connection

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    db_ok = check_database_connection()
    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "environment": settings.app_env,
        "database": "connected" if db_ok else "unavailable",
    }
