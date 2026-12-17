from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass(slots=True)
class NormalizedJob:
    """Standardized job payload returned by any source adapter."""

    external_id: str
    source_key: str
    title: str
    company_name: str
    apply_url: str
    location: Optional[str] = None
    employment_type: Optional[str] = None
    description: Optional[str] = None
    posted_at: Optional[datetime] = None
    raw_payload: Dict[str, Any] = field(default_factory=dict)


class JobSourceAdapter(ABC):
    """Extensible interface for future job-source integrations.

    Implementations must respect each platform's terms, API permissions,
    and access restrictions. Never bypass CAPTCHA, MFA, or anti-bot controls.
    """

    source_key: str
    display_name: str
    category: str

    @abstractmethod
    async def fetch_jobs(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        limit: int = 50,
    ) -> List[NormalizedJob]:
        """Fetch and normalize jobs from this source."""

    @abstractmethod
    def supports_official_api(self) -> bool:
        """Return True if the adapter uses an official public API or feed."""
