from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True, slots=True)
class SourceMetadata:
    key: str
    name: str
    category: str
    status: str = "planned"


SUPPORTED_SOURCES: List[SourceMetadata] = [
    SourceMetadata("greenhouse", "Greenhouse", "ATS"),
    SourceMetadata("lever", "Lever", "ATS"),
    SourceMetadata("ashby", "Ashby", "ATS"),
    SourceMetadata("smartrecruiters", "SmartRecruiters", "ATS"),
    SourceMetadata("linkedin", "LinkedIn", "Job Portal"),
    SourceMetadata("indeed", "Indeed", "Job Portal"),
    SourceMetadata("naukri", "Naukri", "Job Portal"),
    SourceMetadata("glassdoor", "Glassdoor", "Job Portal"),
    SourceMetadata("internshala", "Internshala", "Internship Portal"),
    SourceMetadata("wellfound", "Wellfound", "Startup Platform"),
    SourceMetadata("yc_work_at_a_startup", "Y Combinator Work at a Startup", "Startup Platform"),
    SourceMetadata("company_career_page", "Company Career Pages", "Direct"),
    SourceMetadata("rss_feed", "RSS Feeds & Public Announcements", "Feed"),
]


def list_registered_sources() -> List[Dict[str, str]]:
    """Return metadata for all planned/registered job-source adapters."""
    return [
        {
            "key": source.key,
            "name": source.name,
            "category": source.category,
            "status": source.status,
        }
        for source in SUPPORTED_SOURCES
    ]
