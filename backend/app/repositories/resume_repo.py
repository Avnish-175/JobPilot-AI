from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.resume import Resume


class ResumeRepository:
    """Data access layer for Resume records."""

    def __init__(self, db: Session):
        self.db = db

    def list_by_candidate(self, candidate_id: int) -> List[Resume]:
        stmt = (
            select(Resume)
            .where(Resume.candidate_id == candidate_id)
            .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, resume_id: int, candidate_id: int) -> Optional[Resume]:
        stmt = select(Resume).where(
            Resume.id == resume_id,
            Resume.candidate_id == candidate_id,
        )
        return self.db.scalar(stmt)

    def get_by_hash(self, candidate_id: int, file_hash: str) -> Optional[Resume]:
        stmt = select(Resume).where(
            Resume.candidate_id == candidate_id,
            Resume.file_hash == file_hash,
        )
        return self.db.scalar(stmt)

    def create(self, resume: Resume) -> Resume:
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def save(self, resume: Resume) -> Resume:
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def delete(self, resume: Resume) -> None:
        self.db.delete(resume)
        self.db.commit()

    def clear_primary(self, candidate_id: int) -> None:
        stmt = (
            update(Resume)
            .where(Resume.candidate_id == candidate_id, Resume.is_primary.is_(True))
            .values(is_primary=False)
        )
        self.db.execute(stmt)
        self.db.commit()
