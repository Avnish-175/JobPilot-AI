from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CandidateProfileBase(BaseModel):
    full_name: str = Field(default="", max_length=150)
    email: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    education: str = Field(min_length=1, max_length=255)
    graduation_year: int = Field(ge=1990, le=2040)
    experience_level: str = Field(min_length=1, max_length=100)
    target_roles: List[str] = Field(default_factory=list)
    employment_types: List[str] = Field(default_factory=list)
    preferred_location: str = Field(min_length=1, max_length=255)
    expected_salary: str = Field(min_length=1, max_length=100)
    joining_timeline: str = Field(min_length=1, max_length=255)
    notes: Optional[str] = None


class CandidateProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=150)
    email: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    education: Optional[str] = Field(default=None, min_length=1, max_length=255)
    graduation_year: Optional[int] = Field(default=None, ge=1990, le=2040)
    experience_level: Optional[str] = Field(default=None, min_length=1, max_length=100)
    target_roles: Optional[List[str]] = None
    employment_types: Optional[List[str]] = None
    preferred_location: Optional[str] = Field(default=None, min_length=1, max_length=255)
    expected_salary: Optional[str] = Field(default=None, min_length=1, max_length=100)
    joining_timeline: Optional[str] = Field(default=None, min_length=1, max_length=255)
    notes: Optional[str] = None


class CandidateProfileResponse(CandidateProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
