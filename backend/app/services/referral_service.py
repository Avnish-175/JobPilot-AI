import re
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
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise AppError("A valid http/https URL is required.", status_code=400)
        return url.strip()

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
        profile_url = self._validate_http_url(payload.profile_url)
        source_url = self._validate_http_url(payload.source_url)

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
            async with httpx.AsyncClient(follow_redirects=True) as client:
                resp = await client.get(url, timeout=10.0)
                if resp.status_code >= 400:
                    raise AppError(f"Could not fetch public page (HTTP {resp.status_code}).", status_code=422)
                html_text = resp.text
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
        for field, value in payload.model_dump(exclude_unset=True).items():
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
        if payload.channel == "email" and not contact.public_email:
            raise AppError(
                "Cannot draft an email without a verified public email address.",
                status_code=400,
            )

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
        for field, value in payload.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(outreach, field, value)
        self.db.add(outreach)
        self.db.commit()
        self.db.refresh(outreach)
        return outreach
