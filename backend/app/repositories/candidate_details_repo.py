from typing import List, Type, TypeVar

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

ModelT = TypeVar("ModelT")


class CandidateDetailsRepository:
    """Generic repository for candidate child collections (education, skills, projects, etc.)."""

    def __init__(self, db: Session):
        self.db = db

    def list_items(self, model: Type[ModelT], candidate_id: int) -> List[ModelT]:
        stmt = (
            select(model)
            .where(model.candidate_id == candidate_id)
            .order_by(model.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def replace_items(
        self, model: Type[ModelT], candidate_id: int, items: List[ModelT]
    ) -> List[ModelT]:
        self.db.execute(delete(model).where(model.candidate_id == candidate_id))
        self.db.flush()
        for item in items:
            self.db.add(item)
        self.db.commit()
        return self.list_items(model, candidate_id)
