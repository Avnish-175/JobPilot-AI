from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.models.job import Job
from app.models.tailoring import CoverLetter, GeneratedDocument, TailoredResume
from app.services.candidate_profile_service import CandidateProfileService
from app.services.document_generator import (
    generate_cover_letter_document,
    generate_resume_document,
)
from app.services.resume_service import ResumeService


class PreparationService:
    """Service for resume tailoring, cover letter generation, and private document export."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.profile_service = CandidateProfileService(db)
        self.resume_service = ResumeService(db)

    def _get_job(self, job_id: int) -> Job:
        job = self.db.get(Job, job_id)
        if job is None:
            raise NotFoundError(f"Job {job_id} not found.")
        return job

    def generate_tailored_resume(
        self, job_id: int, original_resume_id: Optional[int] = None
    ) -> TailoredResume:
        profile = self.profile_service.get_or_create_profile()
        job = self._get_job(job_id)

        if original_resume_id is not None:
            self.resume_service.get_resume(original_resume_id)

        skills = [s.name for s in self.profile_service.list_skills() if s.is_verified]
        educations = self.profile_service.list_education()
        projects = self.profile_service.list_projects()
        experiences = self.profile_service.list_experience()
        certifications = self.profile_service.list_certifications()

        job_req_lower = {s.lower() for s in (job.required_skills or [])}
        prioritized_skills = sorted(
            skills, key=lambda s: (0 if s.lower() in job_req_lower else 1, s.lower())
        )
        matched_keywords = [s for s in skills if s.lower() in job_req_lower]

        header = " | ".join(
            p
            for p in (
                profile.full_name or "Candidate",
                profile.email,
                profile.phone,
                profile.location or profile.preferred_location,
                profile.linkedin_url,
                profile.github_url,
            )
            if p
        )

        summary = (
            f"{profile.education} ({profile.graduation_year}) candidate targeting "
            f"{job.title} at {job.company_name}. "
            f"Verified skills include {', '.join(prioritized_skills[:8])}."
            if prioritized_skills
            else f"{profile.education} ({profile.graduation_year}) candidate targeting {job.title}."
        )
        polished_summary = self._try_ollama_polish(
            f"Rewrite this factual candidate summary in 2 concise sentences for {job.title} "
            f"without adding any new skills or claims:\n{summary}"
        )

        content_json: Dict[str, Any] = {
            "header": header,
            "summary": polished_summary or summary,
            "skills": prioritized_skills,
            "education": [
                f"{e.degree}{f' ({e.branch})' if e.branch else ''} — {e.institution}"
                f"{f' | {e.grade}' if e.grade else ''}"
                for e in educations
            ]
            or [f"{profile.education} ({profile.graduation_year})"],
            "experience": [
                (
                    f"{ex.job_title} at {ex.organization}"
                    + (
                        f" ({ex.start_date} - " + (ex.end_date or "Present") + ")"
                        if ex.start_date
                        else ""
                    )
                    + (f": {ex.description}" if ex.description else "")
                )
                for ex in experiences
            ],
            "projects": [
                f"{p.name}{f': {p.description}' if p.description else ''}"
                for p in projects
            ],
            "certifications": [
                f"{c.name}{f' ({c.issuing_organization})' if c.issuing_organization else ''}"
                for c in certifications
            ],
        }

        version_num = (
            self.db.scalar(
                select(func.count(TailoredResume.id)).where(
                    TailoredResume.candidate_id == profile.id,
                    TailoredResume.job_id == job.id,
                )
            )
            or 0
        ) + 1

        record = TailoredResume(
            candidate_id=profile.id,
            original_resume_id=original_resume_id,
            job_id=job.id,
            version_number=version_num,
            generation_method="ollama+deterministic" if polished_summary else "deterministic",
            content_json=content_json,
            added_keywords=matched_keywords,
            selected_skills=prioritized_skills,
            change_explanations=[
                f"Prioritized {len(matched_keywords)} verified skill(s) matching job requirements.",
                "Preserved all verified education, projects, and experience without fabrication.",
            ],
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_tailored_resumes(self, job_id: Optional[int] = None) -> List[TailoredResume]:
        profile = self.profile_service.get_or_create_profile()
        stmt = select(TailoredResume).where(TailoredResume.candidate_id == profile.id)
        if job_id is not None:
            stmt = stmt.where(TailoredResume.job_id == job_id)
        stmt = stmt.order_by(TailoredResume.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_tailored_resume(self, tailored_id: int) -> TailoredResume:
        profile = self.profile_service.get_or_create_profile()
        record = self.db.get(TailoredResume, tailored_id)
        if record is None or record.candidate_id != profile.id:
            raise NotFoundError(f"Tailored resume {tailored_id} not found.")
        return record

    def update_tailored_resume(
        self, tailored_id: int, content_json: Dict[str, Any]
    ) -> TailoredResume:
        record = self.get_tailored_resume(tailored_id)
        record.content_json = content_json
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def generate_cover_letter(self, job_id: int) -> CoverLetter:
        profile = self.profile_service.get_or_create_profile()
        job = self._get_job(job_id)
        skills = [s.name for s in self.profile_service.list_skills() if s.is_verified]
        projects = self.profile_service.list_projects()

        name = profile.full_name or "Candidate"
        top_skills = ", ".join(skills[:6])
        top_project = projects[0].name if projects else None

        draft = (
            f"Dear Hiring Team at {job.company_name},\n\n"
            f"I am writing to express my interest in the {job.title} position at {job.company_name}. "
            f"I am pursuing {profile.education} (graduating {profile.graduation_year}). "
            + (f"My verified skills include {top_skills}.\n\n" if skills else "My academic background has prepared me to continue learning in this role.\n\n")
            + (
                f"In my project work, including {top_project}, I applied these skills to build practical solutions. "
                if top_project
                else ""
            )
            + f"I would welcome the opportunity to contribute to your team.\n\n"
            f"Sincerely,\n{name}"
        )

        polished = self._try_ollama_polish(
            f"Refine this cover letter for clarity while keeping every fact strictly unchanged:\n\n{draft}"
        )

        version_num = (
            self.db.scalar(
                select(func.count(CoverLetter.id)).where(
                    CoverLetter.candidate_id == profile.id,
                    CoverLetter.job_id == job.id,
                )
            )
            or 0
        ) + 1

        record = CoverLetter(
            candidate_id=profile.id,
            job_id=job.id,
            version_number=version_num,
            generation_method="ollama+template" if polished else "template",
            content=polished or draft,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_cover_letters(self, job_id: Optional[int] = None) -> List[CoverLetter]:
        profile = self.profile_service.get_or_create_profile()
        stmt = select(CoverLetter).where(CoverLetter.candidate_id == profile.id)
        if job_id is not None:
            stmt = stmt.where(CoverLetter.job_id == job_id)
        stmt = stmt.order_by(CoverLetter.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_cover_letter(self, cover_letter_id: int) -> CoverLetter:
        profile = self.profile_service.get_or_create_profile()
        record = self.db.get(CoverLetter, cover_letter_id)
        if record is None or record.candidate_id != profile.id:
            raise NotFoundError(f"Cover letter {cover_letter_id} not found.")
        return record

    def update_cover_letter(self, cover_letter_id: int, content: str) -> CoverLetter:
        record = self.get_cover_letter(cover_letter_id)
        record.content = content
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def export_tailored_resume(
        self, tailored_id: int, file_format: str
    ) -> GeneratedDocument:
        record = self.get_tailored_resume(tailored_id)
        filename, path, size = generate_resume_document(record.content_json, file_format)
        doc = GeneratedDocument(
            candidate_id=record.candidate_id,
            job_id=record.job_id,
            document_type="tailored_resume",
            source_record_id=record.id,
            file_format=file_format.lower(),
            stored_filename=filename,
            file_path=str(path),
            file_size=size,
        )
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def export_cover_letter(
        self, cover_letter_id: int, file_format: str
    ) -> GeneratedDocument:
        record = self.get_cover_letter(cover_letter_id)
        filename, path, size = generate_cover_letter_document(record.content, file_format)
        doc = GeneratedDocument(
            candidate_id=record.candidate_id,
            job_id=record.job_id,
            document_type="cover_letter",
            source_record_id=record.id,
            file_format=file_format.lower(),
            stored_filename=filename,
            file_path=str(path),
            file_size=size,
        )
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def list_generated_documents(self, job_id: Optional[int] = None) -> List[GeneratedDocument]:
        profile = self.profile_service.get_or_create_profile()
        stmt = select(GeneratedDocument).where(GeneratedDocument.candidate_id == profile.id)
        if job_id is not None:
            stmt = stmt.where(GeneratedDocument.job_id == job_id)
        stmt = stmt.order_by(GeneratedDocument.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_document_path(self, document_id: int) -> Path:
        profile = self.profile_service.get_or_create_profile()
        doc = self.db.get(GeneratedDocument, document_id)
        if doc is None or doc.candidate_id != profile.id:
            raise NotFoundError(f"Generated document {document_id} not found.")
        resolved = Path(doc.file_path).resolve()
        allowed_root = self.settings.generated_docs_dir.resolve()
        if allowed_root not in resolved.parents or not resolved.exists():
            raise AppError("Document file is missing or outside allowed storage.", status_code=404)
        return resolved

    def _try_ollama_polish(self, prompt: str) -> Optional[str]:
        try:
            response = httpx.post(
                f"{self.settings.ollama_base_url}/api/generate",
                json={
                    "model": self.settings.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=6.0,
            )
            if response.status_code == 200:
                text = response.json().get("response")
                if isinstance(text, str) and text.strip():
                    return text.strip()
        except Exception:
            return None
        return None
