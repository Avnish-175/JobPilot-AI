from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class ReferralContactCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=255)
    job_id: Optional[int] = None
    full_name: str = Field(min_length=1, max_length=150)
    title: Optional[str] = Field(default=None, max_length=255)
    department: Optional[str] = Field(default=None, max_length=150)
    profile_url: str = Field(min_length=1, max_length=1000)
    public_email: Optional[str] = Field(default=None, max_length=255)
    source_url: str = Field(min_length=1, max_length=1000)
    verification_status: Literal["unverified", "public_verified", "user_verified"] = "unverified"


class ReferralContactUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    title: Optional[str] = Field(default=None, max_length=255)
    department: Optional[str] = Field(default=None, max_length=150)
    public_email: Optional[str] = Field(default=None, max_length=255)
    verification_status: Optional[Literal["unverified", "public_verified", "user_verified"]] = None


class ReferralDiscoverRequest(BaseModel):
    company_name: str = Field(min_length=1, max_length=255)
    public_team_url: str = Field(min_length=1, max_length=1000)
    job_id: Optional[int] = None


class ReferralContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_id: Optional[int] = None
    company_name: str
    full_name: str
    title: Optional[str] = None
    department: Optional[str] = None
    profile_url: str
    public_email: Optional[str] = None
    source_url: str
    discovered_at: datetime
    verification_status: str
    relevance_score: float
    relevance_explanation: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class OutreachDraftRequest(BaseModel):
    contact_id: int
    job_id: Optional[int] = None
    channel: str = Field(default="linkedin_message", pattern="^(linkedin_connection|linkedin_message|email)$")
    shared_context: Optional[str] = Field(default=None, max_length=500)


class OutreachUpdateRequest(BaseModel):
    message: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    status: Optional[str] = Field(
        default=None,
        pattern="^(Draft|Ready to Send|Sent|Replied|No Response|Closed)$",
    )


class ReferralOutreachResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    contact_id: int
    job_id: Optional[int] = None
    channel: str
    message: str
    status: str
    created_at: datetime
    updated_at: datetime
