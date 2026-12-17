import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.integrations.base import JobSourceAdapter, NormalizedJob
from app.integrations.boards_config import DEFAULT_ATS_BOARDS
from app.utils.job_normalizer import sanitize_html_to_text

REQUEST_TIMEOUT = 10.0
MAX_RETRIES = 2


async def _get_json_with_retry(
    client: httpx.AsyncClient, url: str, params: Optional[Dict[str, Any]] = None
) -> Optional[Dict[str, Any] | List[Any]]:
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = await client.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if response.status_code == 429 or response.status_code >= 500:
                if attempt < MAX_RETRIES:
                    retry_after = response.headers.get("Retry-After")
                    try:
                        delay = min(float(retry_after), 10.0) if retry_after else 1.5 * (attempt + 1)
                    except ValueError:
                        delay = 1.5 * (attempt + 1)
                    await asyncio.sleep(delay)
                    continue
                return None
            if response.status_code >= 400:
                return None
            return response.json()
        except (httpx.HTTPError, ValueError):
            if attempt < MAX_RETRIES:
                await asyncio.sleep(0.8 * (attempt + 1))
                continue
            return None
    return None


class GreenhouseAdapter(JobSourceAdapter):
    source_key = "greenhouse"
    display_name = "Greenhouse"
    category = "ATS"

    def supports_official_api(self) -> bool:
        return True

    async def fetch_jobs(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        limit: int = 50,
    ) -> List[NormalizedJob]:
        results: List[NormalizedJob] = []
        boards = DEFAULT_ATS_BOARDS.get("greenhouse", [])
        async with httpx.AsyncClient() as client:
            for board in boards:
                if len(results) >= limit:
                    break
                token = board["board_token"]
                company = board["company"]
                url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
                data = await _get_json_with_retry(client, url, params={"content": "true"})
                if not isinstance(data, dict):
                    continue
                for item in data.get("jobs", []):
                    if len(results) >= limit:
                        break
                    title = item.get("title") or ""
                    loc = (item.get("location") or {}).get("name")
                    if query and query.lower() not in title.lower():
                        continue
                    if location and loc and location.lower() not in loc.lower():
                        continue
                    apply_url = item.get("absolute_url") or ""
                    if not apply_url:
                        continue
                    results.append(
                        NormalizedJob(
                            external_id=str(item.get("id")),
                            source_key=self.source_key,
                            title=title,
                            company_name=company,
                            apply_url=apply_url,
                            location=loc,
                            description=sanitize_html_to_text(item.get("content")),
                            posted_at=_parse_iso_datetime(item.get("updated_at")),
                            raw_payload={"board_token": token},
                        )
                    )
        return results


class LeverAdapter(JobSourceAdapter):
    source_key = "lever"
    display_name = "Lever"
    category = "ATS"

    def supports_official_api(self) -> bool:
        return True

    async def fetch_jobs(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        limit: int = 50,
    ) -> List[NormalizedJob]:
        results: List[NormalizedJob] = []
        boards = DEFAULT_ATS_BOARDS.get("lever", [])
        async with httpx.AsyncClient() as client:
            for board in boards:
                if len(results) >= limit:
                    break
                token = board["board_token"]
                company = board["company"]
                url = f"https://api.lever.co/v0/postings/{token}"
                data = await _get_json_with_retry(client, url, params={"mode": "json"})
                if not isinstance(data, list):
                    continue
                for item in data:
                    if len(results) >= limit:
                        break
                    title = item.get("text") or ""
                    categories = item.get("categories") or {}
                    loc = categories.get("location")
                    if query and query.lower() not in title.lower():
                        continue
                    if location and loc and location.lower() not in loc.lower():
                        continue
                    apply_url = item.get("hostedUrl") or item.get("applyUrl") or ""
                    if not apply_url:
                        continue
                    created_ms = item.get("createdAt")
                    posted_at = (
                        datetime.fromtimestamp(created_ms / 1000.0, tz=timezone.utc)
                        if isinstance(created_ms, (int, float))
                        else None
                    )
                    results.append(
                        NormalizedJob(
                            external_id=str(item.get("id")),
                            source_key=self.source_key,
                            title=title,
                            company_name=company,
                            apply_url=apply_url,
                            location=loc,
                            employment_type=categories.get("commitment"),
                            description=sanitize_html_to_text(item.get("descriptionPlain") or item.get("description")),
                            posted_at=posted_at,
                            raw_payload={"board_token": token},
                        )
                    )
        return results


class AshbyAdapter(JobSourceAdapter):
    source_key = "ashby"
    display_name = "Ashby"
    category = "ATS"

    def supports_official_api(self) -> bool:
        return True

    async def fetch_jobs(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        limit: int = 50,
    ) -> List[NormalizedJob]:
        results: List[NormalizedJob] = []
        boards = DEFAULT_ATS_BOARDS.get("ashby", [])
        async with httpx.AsyncClient() as client:
            for board in boards:
                if len(results) >= limit:
                    break
                token = board["board_token"]
                company = board["company"]
                url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"
                data = await _get_json_with_retry(client, url)
                if not isinstance(data, dict):
                    continue
                for item in data.get("jobs", []):
                    if len(results) >= limit:
                        break
                    title = item.get("title") or ""
                    loc = item.get("location")
                    if query and query.lower() not in title.lower():
                        continue
                    if location and loc and location.lower() not in loc.lower():
                        continue
                    apply_url = item.get("jobUrl") or item.get("applyUrl") or ""
                    if not apply_url:
                        continue
                    results.append(
                        NormalizedJob(
                            external_id=str(item.get("id")),
                            source_key=self.source_key,
                            title=title,
                            company_name=company,
                            apply_url=apply_url,
                            location=loc,
                            employment_type=item.get("employmentType"),
                            description=sanitize_html_to_text(item.get("descriptionHtml") or item.get("descriptionPlain")),
                            posted_at=_parse_iso_datetime(item.get("publishedAt")),
                            raw_payload={"board_token": token},
                        )
                    )
        return results


class SmartRecruitersAdapter(JobSourceAdapter):
    source_key = "smartrecruiters"
    display_name = "SmartRecruiters"
    category = "ATS"

    def supports_official_api(self) -> bool:
        return True

    async def fetch_jobs(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        limit: int = 50,
    ) -> List[NormalizedJob]:
        results: List[NormalizedJob] = []
        boards = DEFAULT_ATS_BOARDS.get("smartrecruiters", [])
        async with httpx.AsyncClient() as client:
            for board in boards:
                if len(results) >= limit:
                    break
                token = board["board_token"]
                company = board["company"]
                url = f"https://api.smartrecruiters.com/v1/companies/{token}/postings"
                data = await _get_json_with_retry(client, url, params={"limit": min(limit, 50)})
                if not isinstance(data, dict):
                    continue
                for item in data.get("content", []):
                    if len(results) >= limit:
                        break
                    title = item.get("name") or ""
                    loc_obj = item.get("location") or {}
                    loc = ", ".join(
                        p for p in (loc_obj.get("city"), loc_obj.get("country")) if p
                    ) or None
                    if query and query.lower() not in title.lower():
                        continue
                    if location and loc and location.lower() not in loc.lower():
                        continue
                    posting_id = str(item.get("id"))
                    apply_url = f"https://jobs.smartrecruiters.com/{token}/{posting_id}"
                    results.append(
                        NormalizedJob(
                            external_id=posting_id,
                            source_key=self.source_key,
                            title=title,
                            company_name=company,
                            apply_url=apply_url,
                            location=loc,
                            employment_type=(item.get("typeOfEmployment") or {}).get("label"),
                            posted_at=_parse_iso_datetime(item.get("releasedDate")),
                            raw_payload={"board_token": token},
                        )
                    )
        return results


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
