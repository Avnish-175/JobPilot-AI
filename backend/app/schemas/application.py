from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    job_id: int
    tailored_resume_id: Optional[int] = None
    cover_letter_id: Optional[int] = None


class ApplicationFieldSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    field_name: str
    field_label: str
    field_type: str
    is_required: bool
    mapped_value: Optional[str] = None
    value_source: str
    needs_manual_input: bool


class ApplicationFieldUpdateItem(BaseModel):
    id: int
    mapped_value: Optional[str] = None


class AutomationRunSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    pause_reason: Optional[str] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class ApplicationSubmitApproval(BaseModel):
    approved: bool = Field(default=False)
    confirmation_reference: Optional[str] = Field(default=None, max_length=255)


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_id: int
    tailored_resume_id: Optional[int] = None
    cover_letter_id: Optional[int] = None
    application_url: str
    status: str
    confirmation_reference: Optional[str] = None
    submitted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    fields: List[ApplicationFieldSchema] = Field(default_factory=list)
    runs: List[AutomationRunSchema] = Field(default_factory=list)


class BrowserSessionResponse(BaseModel):
    active: bool
    url: Optional[str] = None
    message: str
