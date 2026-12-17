from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    original_filename: str
    file_size: int
    mime_type: str
    file_hash: str
    parsing_status: str
    is_primary: bool
    extraction_warnings: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    parsed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ResumeParsedDataResponse(BaseModel):
    id: int
    original_filename: str
    parsing_status: str
    raw_text: Optional[str] = None
    parsed_data: Optional[Dict[str, Any]] = None
    extraction_warnings: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    parsed_at: Optional[datetime] = None
