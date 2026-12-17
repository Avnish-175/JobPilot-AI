from sqlalchemy.orm import Session

from app.models.candidate_profile import CandidateProfile
from app.repositories.candidate_profile_repo import CandidateProfileRepository
from app.schemas.candidate_profile import CandidateProfileUpdate

DEFAULT_PROFILE_SEED = {
    "full_name": "",
    "education": "B.Tech Computer Science and Engineering",
    "graduation_year": 2027,
    "experience_level": "Fresher",
    "target_roles": [
        "AI Engineer",
        "GenAI Engineer",
        "Machine Learning Engineer",
        "Java Backend Developer",
        "Software Development Engineer",
    ],
    "employment_types": ["Full-time", "Internship"],
    "preferred_location": "Anywhere in India",
    "expected_salary": "₹4–6 LPA",
    "joining_timeline": "After graduation in 2027",
}


class CandidateProfileService:
    """Business logic for reading and updating the candidate profile."""

    def __init__(self, db: Session):
        self.repo = CandidateProfileRepository(db)

    def get_or_create_profile(self) -> CandidateProfile:
        profile = self.repo.get_primary()
        if profile is None:
            profile = CandidateProfile(**DEFAULT_PROFILE_SEED)
            profile = self.repo.create(profile)
        return profile

    def update_profile(self, payload: CandidateProfileUpdate) -> CandidateProfile:
        profile = self.get_or_create_profile()
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(profile, field, value)
        return self.repo.save(profile)
