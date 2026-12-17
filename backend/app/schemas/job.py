from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_source_id: str
    source_name: str
    company_name: str
    title: str
    description: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    location: Optional[str] = None
    work_mode: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: Optional[str] = None
    salary_text: Optional[str] = None
    eligibility_info: Optional[str] = None
    graduation_batch: Optional[str] = None
    posted_at: Optional[datetime] = None
    original_url: str
    application_url: str
    first_discovered_at: datetime
    last_verified_at: datetime
    is_active: bool
    is_saved: bool = False


class JobListResponse(BaseModel):
    items: List[JobResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DiscoverRequest(BaseModel):
    query: Optional[str] = None
    location: Optional[str] = None
    sources: Optional[List[str]] = None
    limit_per_source: int = Field(default=30, ge=1, le=100)


class SourceRunResult(BaseModel):
    source: str
    status: str
    fetched: int
    created: int
    updated: int
    error: Optional[str] = None


class DiscoverResponse(BaseModel):
    total_fetched: int
    total_created: int
    total_updated: int
    results: List[SourceRunResult]


class JobStatsResponse(BaseModel):
    total_jobs: int
    active_jobs: int
    saved_jobs: int
    last_refreshed_at: Optional[datetime] = None


class JobFiltersResponse(BaseModel):
    sources: List[str]
    employment_types: List[str]
    experience_levels: List[str]
    work_modes: List[str]
    locations: List[str]
    companies: List[str]
