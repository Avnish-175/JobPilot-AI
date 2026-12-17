from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.candidate_profile import (
    CandidateProfileResponse,
    CandidateProfileUpdate,
    CertificationItem,
    EducationItem,
    ExperienceItem,
    ProfileSummaryResponse,
    ProjectItem,
    SkillItem,
)
from app.services.candidate_profile_service import CandidateProfileService

router = APIRouter(prefix="/profile", tags=["Candidate Profile"])


@router.get("", response_model=CandidateProfileResponse)
def get_candidate_profile(db: Session = Depends(get_db)) -> CandidateProfileResponse:
    return CandidateProfileService(db).get_or_create_profile()


@router.put("", response_model=CandidateProfileResponse)
def update_candidate_profile(
    payload: CandidateProfileUpdate,
    db: Session = Depends(get_db),
) -> CandidateProfileResponse:
    return CandidateProfileService(db).update_profile(payload)


@router.get("/summary", response_model=ProfileSummaryResponse)
def get_profile_summary(db: Session = Depends(get_db)) -> ProfileSummaryResponse:
    return CandidateProfileService(db).get_summary()


@router.get("/education", response_model=List[EducationItem])
def get_education(db: Session = Depends(get_db)) -> List[EducationItem]:
    return CandidateProfileService(db).list_education()


@router.put("/education", response_model=List[EducationItem])
def put_education(
    items: List[EducationItem], db: Session = Depends(get_db)
) -> List[EducationItem]:
    return CandidateProfileService(db).replace_education(items)


@router.get("/skills", response_model=List[SkillItem])
def get_skills(db: Session = Depends(get_db)) -> List[SkillItem]:
    return CandidateProfileService(db).list_skills()


@router.put("/skills", response_model=List[SkillItem])
def put_skills(items: List[SkillItem], db: Session = Depends(get_db)) -> List[SkillItem]:
    return CandidateProfileService(db).replace_skills(items)


@router.get("/projects", response_model=List[ProjectItem])
def get_projects(db: Session = Depends(get_db)) -> List[ProjectItem]:
    return CandidateProfileService(db).list_projects()


@router.put("/projects", response_model=List[ProjectItem])
def put_projects(
    items: List[ProjectItem], db: Session = Depends(get_db)
) -> List[ProjectItem]:
    return CandidateProfileService(db).replace_projects(items)


@router.get("/experience", response_model=List[ExperienceItem])
def get_experience(db: Session = Depends(get_db)) -> List[ExperienceItem]:
    return CandidateProfileService(db).list_experience()


@router.put("/experience", response_model=List[ExperienceItem])
def put_experience(
    items: List[ExperienceItem], db: Session = Depends(get_db)
) -> List[ExperienceItem]:
    return CandidateProfileService(db).replace_experience(items)


@router.get("/certifications", response_model=List[CertificationItem])
def get_certifications(db: Session = Depends(get_db)) -> List[CertificationItem]:
    return CandidateProfileService(db).list_certifications()


@router.put("/certifications", response_model=List[CertificationItem])
def put_certifications(
    items: List[CertificationItem], db: Session = Depends(get_db)
) -> List[CertificationItem]:
    return CandidateProfileService(db).replace_certifications(items)
