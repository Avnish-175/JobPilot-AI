from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CandidateProfileBase(BaseModel):
    full_name: str = Field(default="", max_length=150)
    email: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    location: Optional[str] = Field(default=None, max_length=255)
    linkedin_url: Optional[str] = Field(default=None, max_length=500)
    github_url: Optional[str] = Field(default=None, max_length=500)
    portfolio_url: Optional[str] = Field(default=None, max_length=500)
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
    location: Optional[str] = Field(default=None, max_length=255)
    linkedin_url: Optional[str] = Field(default=None, max_length=500)
    github_url: Optional[str] = Field(default=None, max_length=500)
    portfolio_url: Optional[str] = Field(default=None, max_length=500)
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


class EducationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    institution: str = Field(min_length=1, max_length=255)
    degree: str = Field(min_length=1, max_length=255)
    branch: Optional[str] = Field(default=None, max_length=255)
    start_year: Optional[int] = Field(default=None, ge=1980, le=2040)
    graduation_year: Optional[int] = Field(default=None, ge=1980, le=2040)
    grade: Optional[str] = Field(default=None, max_length=64)
    coursework: List[str] = Field(default_factory=list)
    is_verified: bool = True


class SkillItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=100)
    proficiency_level: Optional[str] = Field(default=None, max_length=64)
    years_of_experience: Optional[str] = Field(default=None, max_length=64)
    is_verified: bool = True


class ProjectItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)
    project_url: Optional[str] = Field(default=None, max_length=500)
    github_url: Optional[str] = Field(default=None, max_length=500)
    contributions: List[str] = Field(default_factory=list)
    achievements: List[str] = Field(default_factory=list)
    is_verified: bool = True


class ExperienceItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    organization: str = Field(min_length=1, max_length=255)
    job_title: str = Field(min_length=1, max_length=255)
    employment_type: Optional[str] = Field(default=None, max_length=100)
    start_date: Optional[str] = Field(default=None, max_length=64)
    end_date: Optional[str] = Field(default=None, max_length=64)
    description: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)
    is_verified: bool = True


class CertificationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    name: str = Field(min_length=1, max_length=255)
    issuing_organization: Optional[str] = Field(default=None, max_length=255)
    issue_date: Optional[str] = Field(default=None, max_length=64)
    credential_url: Optional[str] = Field(default=None, max_length=500)
    is_verified: bool = True


class ProfileSummaryResponse(BaseModel):
    uploaded_resumes_count: int
    primary_resume_id: Optional[int] = None
    primary_resume_filename: Optional[str] = None
    primary_resume_status: Optional[str] = None
    profile_completion_percentage: int
    verified_skills_count: int
    projects_count: int
    experience_count: int
