from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    job_id: int
    job_title: Optional[str] = None
    company_name: Optional[str] = None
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
    job_title: Optional[str] = None
    company_name: Optional[str] = None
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
    events: List[ApplicationEventSchema] = Field(default_factory=list)
    notes: List[ApplicationNoteSchema] = Field(default_factory=list)
    proofs: List[ApplicationProofSchema] = Field(default_factory=list)
    next_follow_up_at: Optional[datetime] = None
    recruiter_name: Optional[str] = None
    recruiter_email: Optional[str] = None
    interview_date: Optional[datetime] = None


class BrowserSessionResponse(BaseModel):
    active: bool
    url: Optional[str] = None
    message: str


class ApplicationEventSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    previous_status: Optional[str] = None
    new_status: str
    change_source: str
    note: Optional[str] = None
    created_at: datetime


class ApplicationNoteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    content: str
    created_at: datetime


class ApplicationProofSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    proof_type: str
    original_filename: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    created_at: datetime


class ApplicationStatsResponse(BaseModel):
    total: int = 0
    preparing: int = 0
    ready_for_review: int = 0
    applied: int = 0
    assessment: int = 0
    interview: int = 0
    offer: int = 0
    rejected: int = 0
    withdrawn: int = 0
    unconfirmed: int = 0
    expired: int = 0
    failed: int = 0


class ApplicationStatusUpdate(BaseModel):
    status: str = Field(min_length=1, max_length=32)
    note: Optional[str] = Field(default=None, max_length=4000)


class ApplicationFollowUpUpdate(BaseModel):
    next_follow_up_at: Optional[datetime] = None
    recruiter_name: Optional[str] = Field(default=None, max_length=150)
    recruiter_email: Optional[str] = Field(default=None, max_length=255)
    interview_date: Optional[datetime] = None


class ApplicationNoteCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
