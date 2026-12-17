from app.models.application import (
    Application,
    ApplicationEvent,
    ApplicationField,
    ApplicationNote,
    ApplicationProof,
    AutomationRun,
)
from app.models.base import Base
from app.models.candidate_details import (
    CandidateCertification,
    CandidateEducation,
    CandidateExperience,
    CandidateProject,
    CandidateSkill,
)
from app.models.candidate_profile import CandidateProfile
from app.models.job import Job, JobSearch, SavedJob
from app.models.job_match import JobMatch
from app.models.notification import Notification, NotificationPreference
from app.models.referral import ReferralContact, ReferralOutreach
from app.models.resume import Resume
from app.models.tailoring import CoverLetter, GeneratedDocument, TailoredResume

__all__ = [
    "Base",
    "CandidateProfile",
    "Resume",
    "CandidateEducation",
    "CandidateSkill",
    "CandidateProject",
    "CandidateExperience",
    "CandidateCertification",
    "Job",
    "JobSearch",
    "SavedJob",
    "JobMatch",
    "TailoredResume",
    "CoverLetter",
    "GeneratedDocument",
    "ReferralContact",
    "ReferralOutreach",
    "Application",
    "ApplicationField",
    "AutomationRun",
    "ApplicationProof",
    "ApplicationEvent",
    "ApplicationNote",
    "Notification",
    "NotificationPreference",
]
