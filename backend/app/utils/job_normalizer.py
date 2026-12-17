import html
import re
from typing import List, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.services.resume_parser import SKILL_CATALOG

TAG_RE = re.compile(r"<[^>]+>")
WHITESPACE_RE = re.compile(r"\\s+")
TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid", "gh_src"}
TRACKING_PREFIXES = ("utm_",)


def sanitize_html_to_text(raw_html: Optional[str]) -> Optional[str]:
    """Strip markup and unescape entities before storing source descriptions as text."""
    if not raw_html:
        return None
    unescaped = html.unescape(raw_html)
    stripped = TAG_RE.sub(" ", unescaped)
    cleaned = WHITESPACE_RE.sub(" ", stripped).strip()
    return cleaned or None


def normalize_url(url: str) -> str:
    """Remove tracking parameters while retaining query parameters that may identify a job."""
    parsed = urlsplit(url.strip())
    path = parsed.path.rstrip("/") or "/"
    query = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key.lower() not in TRACKING_PARAMS
        and not key.lower().startswith(TRACKING_PREFIXES)
    ]
    return urlunsplit(
        (parsed.scheme.lower(), parsed.netloc.lower(), path, urlencode(query, doseq=True), "")
    )


def infer_work_mode(location: Optional[str], title: Optional[str] = None) -> Optional[str]:
    """Infer work mode only when the source explicitly signals it."""
    text = f"{location or ''} {title or ''}".lower()
    if re.search(r"\\b(remote|work from home|wfh|fully distributed)\\b", text):
        return "Remote"
    if re.search(r"\\bhybrid\\b", text):
        return "Hybrid"
    if re.search(r"\\b(on[- ]site|onsite|office[- ]based)\\b", text):
        return "Onsite"
    return None


def infer_employment_type(title: Optional[str], raw_type: Optional[str] = None) -> Optional[str]:
    """Normalize an explicit employment type; do not assume unknown jobs are full-time."""
    text = f"{raw_type or ''} {title or ''}".lower()
    if re.search(r"\\b(intern|internship)\\b", text):
        return "Internship"
    if re.search(r"\\b(contract|contractor|fixed[- ]term)\\b", text):
        return "Contract"
    if re.search(r"\\b(part[- ]time)\\b", text):
        return "Part-time"
    if re.search(r"\\b(full[- ]time|permanent)\\b", text):
        return "Full-time"
    return None


def infer_experience_level(title: Optional[str], description: Optional[str] = None) -> Optional[str]:
    """Infer a level only from explicit role wording; unknown is preferable to fabricated data."""
    text = f"{title or ''} {description or ''}".lower()
    if re.search(r"\\b(intern|internship|fresher|new grad|graduate|entry[- ]level|junior)\\b", text):
        return "Fresher / Entry-level"
    if re.search(r"\\b(senior|staff|principal|lead)\\b", text):
        return "Senior"
    if re.search(r"\\b(mid[- ]level|intermediate)\\b", text):
        return "Mid-level"
    return None


def extract_skills_from_text(text: Optional[str]) -> List[str]:
    if not text:
        return []
    found: List[str] = []
    seen = set()
    for keywords in SKILL_CATALOG.values():
        for skill in keywords:
            if skill.lower() in seen:
                continue
            pattern = re.compile(rf"(?<!\\w){re.escape(skill)}(?!\\w)", re.IGNORECASE)
            if pattern.search(text):
                seen.add(skill.lower())
                found.append(skill)
    return found[:15]
