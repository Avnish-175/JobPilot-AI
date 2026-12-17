from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.automation.playwright_runner import close_all_browser_sessions

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Local-first, AI-powered job discovery and application management platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router)


@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "phase": "Phase 6B - Controlled Form Filling & Document Attachment",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


@app.on_event("shutdown")
async def shutdown_browser_sessions() -> None:
    await close_all_browser_sessions()
