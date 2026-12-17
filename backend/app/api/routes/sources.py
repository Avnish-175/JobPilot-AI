from fastapi import APIRouter

from app.integrations.registry import list_registered_sources

router = APIRouter(prefix="/sources", tags=["Job Sources"])


@router.get("")
def get_supported_sources() -> dict:
    return {"sources": list_registered_sources()}
