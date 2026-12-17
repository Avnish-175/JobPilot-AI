import ipaddress
import re
import socket
from typing import List, Optional, Tuple
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, NotFoundError
from app.models.job import Job
from app.models.referral import ReferralContact, ReferralOutreach
from app.schemas.referral import (
    OutreachDraftRequest,
    OutreachUpdateRequest,
    ReferralContactCreate,
    ReferralContactUpdate,
    ReferralDiscoverRequest,
)
from app.services.candidate_profile_service import CandidateProfileService

LINKEDIN_PUBLIC_RE = re.compile(r"https?://(?:www\.)?linkedin\.com/in/[a-zA-Z0-9\-_%]+", re.IGNORECASE)
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


class ReferralService:
    """Service for permitted public referral contact discovery and outreach drafting."""

    def __init__(self, db: Session):
        self.db = db
        self.profile_service = CandidateProfileService(db)

    @staticmethod
    def _validate_http_url(url: str) -> str:
        value = url.strip()
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            raise AppError("A valid public http/https URL is required.", status_code=400)
        if parsed.port not in (None, 80, 443):
            raise AppError("Only standard HTTP/HTTPS ports are allowed.", status_code=400)
        host = parsed.hostname.rstrip(".").lower()
        if host == "localhost" or host.endswith(".localhost") or host == "metadata.google.internal":
            raise AppError("Local and metadata URLs are not allowed.", status_code=400)
        try:
            addresses = {item[4][0] for item in socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)}
        except OSError as exc:
            raise AppError("The public page hostname could not be resolved.", status_code=400) from exc
        if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
            raise AppError("Only publicly routable hostnames are allowed.", status_code=400)
        return value

    def _validate_job(self, job_id: Optional[int]) -> None:
        if job_id is not None and self.db.get(Job, job_id) is None:
            raise NotFoundError(f"Job {job_id} not found.")

    @staticmethod
    def _compute_relevance(title: Optional[str], department: Optional[str]) -> Tuple[float, str]:
        text = f"{title or ''} {department or ''}".lower()
        if any(k in text for k in ("engineering", "ai", "ml", "machine learning", "software", "backend", "tech", "cto", "vp")):
            return 85.0, "Title/department aligns with engineering & technical hiring."
        if any(k in text for k in ("recruit", "talent", "hr", "people", "hiring")):
            return 90.0, "Talent/recruiting role directly relevant to hiring."
        if title or department:
            return 55.0, "Publicly listed team member at target company."
        return 35.0, "Company association known; role/department unknown."

    def create_contact(self, payload: ReferralContactCreate) -> ReferralContact:
        profile = self.profile_service.get_or_create_profile()
        self._validate_job(payload.job_id)
        profile_url = self._validate_http_url(payload.profile_url)
        source_url = self._validate_http_url(payload.source_url)
        if payload.public_email and payload.verification_status == "unverified":
            raise AppError("A public email requires an explicit verified contact status.", status_code=400)
        if payload.public_email and not EMAIL_RE.fullmatch(payload.public_email.strip()):
            raise AppError("A valid email address is required.", status_code=400)

        existing = self.db.scalar(
            select(ReferralContact).where(
                ReferralContact.candidate_id == profile.id,
                ReferralContact.company_name == payload.company_name,
                ReferralContact.profile_url == profile_url,
            )
        )
        if existing:
            raise AppError("This referral contact already exists for the company.", status_code=409)

        score, explanation = self._compute_relevance(payload.title, payload.department)
        contact = ReferralContact(
            candidate_id=profile.id,
            job_id=payload.job_id,
            company_name=payload.company_name.strip(),
            full_name=payload.full_name.strip(),
            title=payload.title,
            department=payload.department,
            profile_url=profile_url,
            public_email=payload.public_email,
            source_url=source_url,
            verification_status=payload.verification_status,
            relevance_score=score,
            relevance_explanation=explanation,
        )
        self.db.add(contact)
        self.db.commit()
        self.db.refresh(contact)
        return contact

    async def discover_from_public_page(self, payload: ReferralDiscoverRequest) -> List[ReferralContact]:
        """Discover publicly listed LinkedIn profile links from an official company page."""
        profile = self.profile_service.get_or_create_profile()
        url = self._validate_http_url(payload.public_team_url)
        if "linkedin.com" in url.lower():
            raise AppError(
                "Direct LinkedIn scraping is not permitted. Provide an official company team/about page URL.",
                status_code=400,
            )

        try:
            self._validate_job(payload.job_id)
            timeout = httpx.Timeout(10.0, connect=5.0)
            async with httpx.AsyncClient(follow_redirects=False, timeout=timeout) as client:
                async with client.stream("GET", url, headers={"User-Agent": "JobPilotAI/1.0"}) as resp:
                    if 300 <= resp.status_code < 400:
                        raise AppError("Redirects are not followed for security. Enter the final public page URL.", status_code=422)
                    if resp.status_code >= 400:
                        raise AppError(f"Could not fetch public page (HTTP {resp.status_code}).", status_code=422)
                    if "text/html" not in resp.headers.get("content-type", "").lower():
                        raise AppError("The supplied URL did not return an HTML page.", status_code=422)
                    chunks = []
                    total = 0
                    async for chunk in resp.aiter_bytes():
                        total += len(chunk)
                        if total > 2 * 1024 * 1024:
                            raise AppError("Public page exceeds the 2 MB discovery limit.", status_code=413)
                        chunks.append(chunk)
                    html_text = b"".join(chunks).decode(resp.encoding or "utf-8", errors="replace")
        except httpx.HTTPError as exc:
            raise AppError(f"Failed to fetch public page: {exc}", status_code=422) from exc

        found_urls = list(dict.fromkeys(LINKEDIN_PUBLIC_RE.findall(html_text)))[:15]
        created: List[ReferralContact] = []

        for prof_url in found_urls:
            existing = self.db.scalar(
                select(ReferralContact).where(
                    ReferralContact.candidate_id == profile.id,
                    ReferralContact.company_name == payload.company_name,
                    ReferralContact.profile_url == prof_url,
                )
            )
            if existing:
                continue
            slug = prof_url.rstrip("/").split("/")[-1].replace("-", " ").title()
            score, explanation = self._compute_relevance(None, None)
            contact = ReferralContact(
                candidate_id=profile.id,
                job_id=payload.job_id,
                company_name=payload.company_name.strip(),
                full_name=slug[:150] or "Public Team Member",
                profile_url=prof_url,
                source_url=url,
                verification_status="unverified",
                relevance_score=score,
                relevance_explanation=explanation,
            )
            self.db.add(contact)
            self.db.commit()
            self.db.refresh(contact)
            created.append(contact)

        return created

    def list_contacts(
        self, company_name: Optional[str] = None, verification_status: Optional[str] = None
    ) -> List[ReferralContact]:
        profile = self.profile_service.get_or_create_profile()
        stmt = select(ReferralContact).where(ReferralContact.candidate_id == profile.id)
        if company_name:
            stmt = stmt.where(ReferralContact.company_name.ilike(f"%{company_name.strip()}%"))
        if verification_status:
            stmt = stmt.where(ReferralContact.verification_status == verification_status)
        stmt = stmt.order_by(ReferralContact.relevance_score.desc(), ReferralContact.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_contact(self, contact_id: int) -> ReferralContact:
        profile = self.profile_service.get_or_create_profile()
        contact = self.db.get(ReferralContact, contact_id)
        if contact is None or contact.candidate_id != profile.id:
            raise NotFoundError(f"Referral contact {contact_id} not found.")
        return contact

    def update_contact(self, contact_id: int, payload: ReferralContactUpdate) -> ReferralContact:
        contact = self.get_contact(contact_id)
        changes = payload.model_dump(exclude_unset=True)
        resulting_status = changes.get("verification_status", contact.verification_status)
        resulting_email = changes.get("public_email", contact.public_email)
        if resulting_email and resulting_status == "unverified":
            raise AppError("A public email requires an explicit verified contact status.", status_code=400)
        if resulting_email and not EMAIL_RE.fullmatch(resulting_email.strip()):
            raise AppError("A valid email address is required.", status_code=400)
        for field, value in changes.items():
            setattr(contact, field, value)
        score, explanation = self._compute_relevance(contact.title, contact.department)
        contact.relevance_score = score
        contact.relevance_explanation = explanation
        self.db.add(contact)
        self.db.commit()
        self.db.refresh(contact)
        return contact

    def delete_contact(self, contact_id: int) -> None:
        contact = self.get_contact(contact_id)
        self.db.delete(contact)
        self.db.commit()

    def generate_outreach(self, payload: OutreachDraftRequest) -> ReferralOutreach:
        profile = self.profile_service.get_or_create_profile()
        contact = self.get_contact(payload.contact_id)
        if payload.channel == "email" and (
            not contact.public_email
            or contact.verification_status not in {"public_verified", "user_verified"}
        ):
            raise AppError("Cannot draft an email without a verified public email address.", status_code=400)

        self._validate_job(payload.job_id)
        job = self.db.get(Job, payload.job_id) if payload.job_id else None
        skills = [s.name for s in self.profile_service.list_skills() if s.is_verified][:4]
        cand_name = profile.full_name or "Candidate"
        role_ref = f"the {job.title} role" if job else "engineering opportunities"
        skills_ref = f" with experience in {', '.join(skills)}" if skills else ""
        context_ref = f" {payload.shared_context.strip()}" if payload.shared_context else ""

        if payload.channel == "linkedin_connection":
            msg = (
                f"Hi {contact.full_name}, I'm {cand_name}, a {profile.education} ({profile.graduation_year}) "
                f"student{skills_ref}.{context_ref} I'm interested in {role_ref} at {contact.company_name} "
                f"and would appreciate connecting."
            )
        else:
            msg = (
                f"Hi {contact.full_name},\n\n"
                f"I hope you're doing well. I'm {cand_name}, pursuing {profile.education} (graduating {profile.graduation_year}){skills_ref}.{context_ref} "
                f"I recently came across {role_ref} at {contact.company_name} and would be grateful for any advice or referral consideration if appropriate.\n\n"
                f"Thank you,\n{cand_name}"
            )

        outreach = ReferralOutreach(
            candidate_id=profile.id,
            contact_id=contact.id,
            job_id=payload.job_id,
            channel=payload.channel,
            message=msg,
            status="Draft",
        )
        self.db.add(outreach)
        self.db.commit()
        self.db.refresh(outreach)
        return outreach

    def list_outreaches(self, contact_id: Optional[int] = None) -> List[ReferralOutreach]:
        profile = self.profile_service.get_or_create_profile()
        stmt = select(ReferralOutreach).where(ReferralOutreach.candidate_id == profile.id)
        if contact_id is not None:
            stmt = stmt.where(ReferralOutreach.contact_id == contact_id)
        stmt = stmt.order_by(ReferralOutreach.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def update_outreach(self, outreach_id: int, payload: OutreachUpdateRequest) -> ReferralOutreach:
        profile = self.profile_service.get_or_create_profile()
        outreach = self.db.get(ReferralOutreach, outreach_id)
        if outreach is None or outreach.candidate_id != profile.id:
            raise NotFoundError(f"Outreach {outreach_id} not found.")
        changes = payload.model_dump(exclude_unset=True)
        if changes.get("job_id") is not None:
            self._validate_job(changes["job_id"])
        for field, value in changes.items():
            if value is not None:
                setattr(outreach, field, value)
        self.db.add(outreach)
        self.db.commit()
        self.db.refresh(outreach)
        return outreach
