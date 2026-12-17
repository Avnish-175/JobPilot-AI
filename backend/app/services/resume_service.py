import hashlib
import io
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import List
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.models.resume import Resume
from app.repositories.resume_repo import ResumeRepository
from app.services.candidate_profile_service import CandidateProfileService
from app.services.resume_parser import parse_resume_text
from app.services.resume_text_extractor import extract_text_from_file


class ResumeService:
    """Business logic for resume upload, storage, parsing, and management."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.repo = ResumeRepository(db)
        self.profile_service = CandidateProfileService(db)

    async def upload_resume(self, file: UploadFile) -> Resume:
        profile = self.profile_service.get_or_create_profile()
        original_filename = Path(file.filename or "resume").name
        suffix = Path(original_filename).suffix.lower()

        if suffix not in self.settings.allowed_resume_extensions:
            raise AppError(
                f"Unsupported file type '{suffix}'. Allowed: {', '.join(self.settings.allowed_resume_extensions)}",
                status_code=400,
            )

        content = await file.read()
        max_bytes = self.settings.max_resume_size_mb * 1024 * 1024
        if len(content) == 0:
            raise AppError("Uploaded file is empty.", status_code=400)
        if len(content) > max_bytes:
            raise AppError(
                f"File exceeds maximum size of {self.settings.max_resume_size_mb} MB.",
                status_code=400,
            )
        if suffix == ".pdf" and not content.startswith(b"%PDF-"):
            raise AppError("Invalid PDF file signature.", status_code=400)
        if suffix == ".docx":
            if not content.startswith(b"PK\x03\x04") or not zipfile.is_zipfile(io.BytesIO(content)):
                raise AppError("Invalid DOCX archive signature.", status_code=400)

        file_hash = hashlib.sha256(content).hexdigest()
        existing = self.repo.get_by_hash(profile.id, file_hash)
        if existing is not None:
            raise AppError(
                f"Duplicate resume detected (matches '{existing.original_filename}').",
                status_code=409,
            )

        self.settings.resumes_dir.mkdir(parents=True, exist_ok=True)
        stored_filename = f"{uuid4().hex}{suffix}"
        destination = (self.settings.resumes_dir / stored_filename).resolve()
        destination.write_bytes(content)

        existing_resumes = self.repo.list_by_candidate(profile.id)
        is_first = len(existing_resumes) == 0

        resume = Resume(
            candidate_id=profile.id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_path=str(destination),
            file_size=len(content),
            mime_type=file.content_type or "application/octet-stream",
            file_hash=file_hash,
            parsing_status="uploaded",
            is_primary=is_first,
        )
        return self.repo.create(resume)

    def list_resumes(self) -> List[Resume]:
        profile = self.profile_service.get_or_create_profile()
        return self.repo.list_by_candidate(profile.id)

    def get_resume(self, resume_id: int) -> Resume:
        profile = self.profile_service.get_or_create_profile()
        resume = self.repo.get_by_id(resume_id, profile.id)
        if resume is None:
            raise NotFoundError(f"Resume {resume_id} not found.")
        return resume

    def delete_resume(self, resume_id: int) -> None:
        resume = self.get_resume(resume_id)
        if resume.parsing_status == "processing":
            raise AppError(
                "Cannot delete a resume while it is being processed.",
                status_code=409,
            )
        file_path = Path(resume.file_path)
        was_primary = resume.is_primary
        candidate_id = resume.candidate_id

        self.repo.delete(resume)
        if file_path.exists():
            file_path.unlink(missing_ok=True)

        if was_primary:
            remaining = self.repo.list_by_candidate(candidate_id)
            if remaining:
                remaining[0].is_primary = True
                self.repo.save(remaining[0])

    def set_primary(self, resume_id: int) -> Resume:
        resume = self.get_resume(resume_id)
        self.repo.clear_primary(resume.candidate_id)
        resume.is_primary = True
        return self.repo.save(resume)

    def parse_resume(self, resume_id: int) -> Resume:
        resume = self.get_resume(resume_id)
        resume.parsing_status = "processing"
        resume.error_message = None
        resume = self.repo.save(resume)

        try:
            raw_text = extract_text_from_file(Path(resume.file_path))
            parsed_data, warnings, needs_review = parse_resume_text(raw_text)
            resume.raw_text = raw_text
            resume.parsed_data = parsed_data
            resume.extraction_warnings = warnings
            resume.parsing_status = "needs_review" if needs_review else "parsed"
            resume.parsed_at = datetime.now(timezone.utc)
            return self.repo.save(resume)
        except Exception as exc:
            resume.parsing_status = "failed"
            resume.error_message = str(exc)
            self.repo.save(resume)
            raise
