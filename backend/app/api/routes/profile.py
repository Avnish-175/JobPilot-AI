from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.candidate_profile import (
    CandidateProfileResponse,
    CandidateProfileUpdate,
)
from app.services.candidate_profile_service import CandidateProfileService

router = APIRouter(prefix="/profile", tags=["Candidate Profile"])


@router.get("", response_model=CandidateProfileResponse)
def get_candidate_profile(db: Session = Depends(get_db)) -> CandidateProfileResponse:
    service = CandidateProfileService(db)
    return service.get_or_create_profile()


@router.put("", response_model=CandidateProfileResponse)
def update_candidate_profile(
    payload: CandidateProfileUpdate,
    db: Session = Depends(get_db),
) -> CandidateProfileResponse:
    service = CandidateProfileService(db)
    return service.update_profile(payload)
