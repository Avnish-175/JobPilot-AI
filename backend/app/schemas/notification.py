from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    title: str
    message: str
    category: str
    related_job_id: Optional[int] = None
    related_application_id: Optional[int] = None
    action_url: Optional[str] = None
    is_read: bool
    created_at: datetime


class NotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_alerts_enabled: bool
    application_reminders_enabled: bool
    interview_reminders_enabled: bool
    status_changes_enabled: bool
    min_match_score: int
    discovery_frequency_hours: int
    reminder_lead_hours: int
    timezone: str


class NotificationPreferenceUpdate(BaseModel):
    job_alerts_enabled: Optional[bool] = None
    application_reminders_enabled: Optional[bool] = None
    interview_reminders_enabled: Optional[bool] = None
    status_changes_enabled: Optional[bool] = None
    min_match_score: Optional[int] = Field(default=None, ge=0, le=100)
    discovery_frequency_hours: Optional[int] = Field(default=None, ge=1, le=168)
    reminder_lead_hours: Optional[int] = Field(default=None, ge=1, le=168)
    timezone: Optional[str] = Field(default=None, min_length=1, max_length=64)

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("timezone must be a valid IANA timezone name") from exc
        return value
