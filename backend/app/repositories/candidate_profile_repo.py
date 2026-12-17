from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.candidate_profile import CandidateProfile


class CandidateProfileRepository:
    """Data access layer for CandidateProfile."""

    def __init__(self, db: Session):
        self.db = db

    def get_primary(self) -> Optional[CandidateProfile]:
        stmt = select(CandidateProfile).order_by(CandidateProfile.id.asc()).limit(1)
        return self.db.scalar(stmt)

    def create(self, profile: CandidateProfile) -> CandidateProfile:
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def save(self, profile: CandidateProfile) -> CandidateProfile:
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile
