from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class JobMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_id: int
    overall_score: float
    score_breakdown: Dict[str, float] = Field(default_factory=dict)
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    additional_preferred_skills: List[str] = Field(default_factory=list)
    relevant_projects: List[str] = Field(default_factory=list)
    relevant_experience: List[str] = Field(default_factory=list)
    matching_explanation: Optional[str] = None
    matching_method: str
    eligibility_status: str
    eligibility_reasons: List[Dict[str, Any]] = Field(default_factory=list)
    evaluated_at: datetime
    algorithm_version: str

    # Joined job summary fields
    job_title: str = ""
    company_name: str = ""
    location: Optional[str] = None
    employment_type: Optional[str] = None
    work_mode: Optional[str] = None
    source_name: str = ""
    application_url: str = ""


class JobMatchListResponse(BaseModel):
    items: List[JobMatchResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class MatchGenerateResponse(BaseModel):
    evaluated_count: int
    created_count: int
    updated_count: int


class MatchStatsResponse(BaseModel):
    total_matched_jobs: int
    highly_matched_jobs: int
    eligible_jobs: int
    potentially_eligible_jobs: int
    unknown_eligibility_jobs: int
