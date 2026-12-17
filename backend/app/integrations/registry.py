from dataclasses import dataclass
from typing import Dict, List, Optional

from app.integrations.ats_adapters import (
    AshbyAdapter,
    GreenhouseAdapter,
    LeverAdapter,
    SmartRecruitersAdapter,
)
from app.integrations.base import JobSourceAdapter


@dataclass(frozen=True, slots=True)
class SourceMetadata:
    key: str
    name: str
    category: str
    status: str
    notes: str = ""


SUPPORTED_SOURCES: List[SourceMetadata] = [
    SourceMetadata("greenhouse", "Greenhouse", "ATS", "Active", "Public job-board API"),
    SourceMetadata("lever", "Lever", "ATS", "Active", "Public postings API"),
    SourceMetadata("ashby", "Ashby", "ATS", "Active", "Public job-board API"),
    SourceMetadata("smartrecruiters", "SmartRecruiters", "ATS", "Active", "Public postings API"),
    SourceMetadata("linkedin", "LinkedIn", "Job Portal", "Manual Link", "No unauthorized scraping; open public search"),
    SourceMetadata("indeed", "Indeed", "Job Portal", "Manual Link", "No unauthorized scraping; open public search"),
    SourceMetadata("naukri", "Naukri", "Job Portal", "Manual Link", "No unauthorized scraping; open public search"),
    SourceMetadata("glassdoor", "Glassdoor", "Job Portal", "Manual Link", "No unauthorized scraping; open public search"),
    SourceMetadata("internshala", "Internshala", "Internship Portal", "Manual Link", "Public search link"),
    SourceMetadata("wellfound", "Wellfound", "Startup Platform", "Manual Link", "Public search link"),
    SourceMetadata("yc_work_at_a_startup", "Y Combinator Work at a Startup", "Startup Platform", "Manual Link", "Public directory link"),
    SourceMetadata("company_career_page", "Company Career Pages", "Direct", "Manual Link", "Direct employer career URLs"),
    SourceMetadata("rss_feed", "RSS Feeds & Public Announcements", "Feed", "Limited", "Configured public feeds"),
]

ACTIVE_ADAPTERS: Dict[str, JobSourceAdapter] = {
    "greenhouse": GreenhouseAdapter(),
    "lever": LeverAdapter(),
    "ashby": AshbyAdapter(),
    "smartrecruiters": SmartRecruitersAdapter(),
}


def get_adapter(source_key: str) -> Optional[JobSourceAdapter]:
    return ACTIVE_ADAPTERS.get(source_key)


def list_registered_sources() -> List[Dict[str, str]]:
    """Return metadata for all registered job sources with honest status."""
    return [
        {
            "key": source.key,
            "name": source.name,
            "category": source.category,
            "status": source.status,
            "notes": source.notes,
        }
        for source in SUPPORTED_SOURCES
    ]
