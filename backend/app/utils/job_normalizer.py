import html
import re
from typing import List, Optional
from urllib.parse import urlparse, urlunparse

from app.services.resume_parser import SKILL_CATALOG

TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\s+")


def sanitize_html_to_text(raw_html: Optional[str]) -> Optional[str]:
    """Strip HTML tags and unescape entities safely without executing content."""
    if not raw_html:
        return None
    unescaped = html.unescape(raw_html)
    stripped = TAG_RE.sub(" ", unescaped)
    cleaned = WHITESPACE_RE.sub(" ", stripped).strip()
    return cleaned or None


def normalize_url(url: str) -> str:
    """Normalize URL for deduplication (strip query params/fragments/trailing slash)."""
    parsed = urlparse(url.strip())
    path = parsed.path.rstrip("/")
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, "", "", ""))


def infer_work_mode(location: Optional[str], title: Optional[str] = None) -> Optional[str]:
    text = f"{location or ''} {title or ''}".lower()
    if "remote" in text:
        return "Remote"
    if "hybrid" in text:
        return "Hybrid"
    if location:
        return "Onsite"
    return None


def infer_employment_type(title: Optional[str], raw_type: Optional[str] = None) -> Optional[str]:
    text = f"{raw_type or ''} {title or ''}".lower()
    if "intern" in text:
        return "Internship"
    if "contract" in text:
        return "Contract"
    if "part-time" in text or "part time" in text:
        return "Part-time"
    return "Full-time"


def infer_experience_level(title: Optional[str], description: Optional[str] = None) -> Optional[str]:
    text = f"{title or ''} {description or ''}".lower()
    if any(k in text for k in ("intern", "fresher", "new grad", "graduate", "2027", "entry level", "entry-level")):
        return "Fresher / Entry-level"
    if any(k in text for k in ("senior", "staff", "principal", "lead", "iii")):
        return "Senior"
    return "Mid-level"


def extract_skills_from_text(text: Optional[str]) -> List[str]:
    if not text:
        return []
    found: List[str] = []
    seen = set()
    for keywords in SKILL_CATALOG.values():
        for skill in keywords:
            if skill.lower() in seen:
                continue
            pattern = re.compile(rf"(?<!\w){re.escape(skill)}(?!\w)", re.IGNORECASE)
            if pattern.search(text):
                seen.add(skill.lower())
                found.append(skill)
    return found[:15]
