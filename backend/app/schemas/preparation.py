from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TailoredResumeCreate(BaseModel):
    job_id: int
    original_resume_id: Optional[int] = None


class TailoredResumeUpdate(BaseModel):
    content_json: Dict[str, Any]


class TailoredResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    original_resume_id: Optional[int] = None
    job_id: int
    version_number: int
    generation_method: str
    content_json: Dict[str, Any]
    added_keywords: List[str] = Field(default_factory=list)
    selected_skills: List[str] = Field(default_factory=list)
    change_explanations: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class CoverLetterCreate(BaseModel):
    job_id: int


class CoverLetterUpdate(BaseModel):
    content: str = Field(min_length=1)


class CoverLetterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_id: int
    version_number: int
    generation_method: str
    content: str
    created_at: datetime
    updated_at: datetime


class GeneratedDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    document_type: str
    source_record_id: int
    file_format: str
    stored_filename: str
    file_size: int
    created_at: datetime
