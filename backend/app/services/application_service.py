from datetime import datetime, timezone
from pathlib import Path
import uuid

from typing import List, Optional, Tuple

from fastapi import UploadFile

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.automation.playwright_runner import (
    close_browser_session,
    fill_application_form,
    get_browser_session_status,
    inspect_application_form,
    read_browser_form_values,
)
from app.core.exceptions import AppError, NotFoundError
from app.models.application import Application, ApplicationEvent, ApplicationField, ApplicationNote, ApplicationProof, AutomationRun
from app.models.job import Job
from app.models.tailoring import GeneratedDocument
from app.models.tailoring import CoverLetter, TailoredResume
from app.schemas.application import ApplicationFieldUpdateItem, ApplicationSubmitApproval
from app.services.candidate_profile_service import CandidateProfileService


class ApplicationService:
    """Controlled application preparation, field mapping, and approval-gated submission."""

    def __init__(self, db: Session):
        self.db = db
        self.profile_service = CandidateProfileService(db)

    def create_or_get_application(
        self,
        job_id: int,
        tailored_resume_id: Optional[int] = None,
        cover_letter_id: Optional[int] = None,
    ) -> Application:
        profile = self.profile_service.get_or_create_profile()
        job = self.db.get(Job, job_id)
        if job is None:
            raise NotFoundError(f"Job {job_id} not found.")

        existing = self.db.scalar(
            select(Application)
            .options(selectinload(Application.fields), selectinload(Application.runs), selectinload(Application.events), selectinload(Application.notes), selectinload(Application.proofs), selectinload(Application.job))
            .where(Application.candidate_id == profile.id, Application.job_id == job_id)
        )
        if existing is not None:
            return existing

        if tailored_resume_id is not None:
            resume = self.db.get(TailoredResume, tailored_resume_id)
            if resume is None or resume.candidate_id != profile.id or resume.job_id != job_id:
                raise AppError("Selected tailored resume does not belong to this candidate and job.", status_code=400)
        if cover_letter_id is not None:
            letter = self.db.get(CoverLetter, cover_letter_id)
            if letter is None or letter.candidate_id != profile.id or letter.job_id != job_id:
                raise AppError("Selected cover letter does not belong to this candidate and job.", status_code=400)

        app = Application(
            candidate_id=profile.id,
            job_id=job.id,
            tailored_resume_id=tailored_resume_id,
            cover_letter_id=cover_letter_id,
            application_url=job.application_url,
            status="preparing",
        )
        self.db.add(app)
        self.db.flush()
        self._record_event(app, None, "Preparing", "system", "Application created.")
        self.db.commit()
        return self.get_application(app.id)

    def list_applications(self) -> List[Application]:
        profile = self.profile_service.get_or_create_profile()
        stmt = (
            select(Application)
            .options(selectinload(Application.fields), selectinload(Application.runs), selectinload(Application.events), selectinload(Application.notes), selectinload(Application.proofs), selectinload(Application.job))
            .where(Application.candidate_id == profile.id)
            .order_by(Application.created_at.desc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_application(self, application_id: int) -> Application:
        profile = self.profile_service.get_or_create_profile()
        stmt = (
            select(Application)
            .options(selectinload(Application.fields), selectinload(Application.runs), selectinload(Application.events), selectinload(Application.notes), selectinload(Application.proofs))
            .where(Application.id == application_id, Application.candidate_id == profile.id)
        )
        app = self.db.execute(stmt).unique().scalar_one_or_none()
        if app is None:
            raise NotFoundError(f"Application {application_id} not found.")
        return app

    async def inspect_and_map_fields(self, application_id: int) -> Application:
        app = self.get_application(application_id)
        if any(r.status == "running" for r in app.runs):
            raise AppError("An automation run is already active for this application.", status_code=409)

        run = AutomationRun(
            application_id=app.id,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(run)
        self.db.commit()

        try:
            result = await inspect_application_form(app.application_url)
        except Exception as exc:
            self.db.rollback()
            failed_run = self.db.get(AutomationRun, run.id)
            failed_app = self.get_application(application_id)
            if failed_run is not None:
                failed_run.status = "failed"
                failed_run.error_message = "Inspection failed safely; no form data was submitted."
                failed_run.finished_at = datetime.now(timezone.utc)
            failed_app.status = "failed"
            self.db.commit()
            return self.get_application(application_id)
        run.finished_at = datetime.now(timezone.utc)

        if result.paused:
            run.status = "paused"
            run.pause_reason = result.pause_reason
            app.status = "paused"
            self.db.add(run)
            self.db.add(app)
            self.db.commit()
            return self.get_application(app.id)

        profile = self.profile_service.get_or_create_profile()
        for f in list(app.fields):
            self.db.delete(f)
        self.db.flush()

        for df in result.fields:
            mapped_val, source, needs_manual = self._map_field_to_profile(df.field_name, df.field_label, profile)
            self.db.add(
                ApplicationField(
                    application_id=app.id,
                    field_name=df.field_name,
                    field_label=df.field_label,
                    field_type=df.field_type,
                    is_required=df.is_required,
                    mapped_value=mapped_val,
                    value_source=source,
                    needs_manual_input=needs_manual,
                )
            )

        run.status = "completed"
        previous_status = self._canonical_status(app.status)
        app.status = "ready_for_review"
        self._record_event(app, previous_status, "Ready for Review", "system", "Application form inspected.")
        self.db.add(run)
        self.db.add(app)
        self.db.commit()
        return self.get_application(app.id)

    def update_fields(self, application_id: int, updates: List[ApplicationFieldUpdateItem]) -> Application:
        app = self.get_application(application_id)
        by_id = {f.id: f for f in app.fields}
        for item in updates:
            field = by_id.get(item.id)
            if field:
                field.mapped_value = item.mapped_value
                field.value_source = "user_edited"
                field.needs_manual_input = not bool(item.mapped_value)
                self.db.add(field)
        self.db.commit()
        return self.get_application(app.id)

    async def fill_and_attach(
        self,
        application_id: int,
        tailored_resume_id: Optional[int] = None,
        cover_letter_id: Optional[int] = None,
    ) -> Application:
        from pathlib import Path

        app = self.get_application(application_id)
        if any(r.status == "running" for r in app.runs):
            raise AppError("An automation run is already active for this application.", status_code=409)
        if not app.fields:
            raise AppError("Inspect the application form and review field mappings before filling it.", status_code=409)

        if tailored_resume_id is not None:
            resume = self.db.get(TailoredResume, tailored_resume_id)
            if resume is None or resume.candidate_id != app.candidate_id or resume.job_id != app.job_id:
                raise AppError("Selected tailored resume does not belong to this candidate and job.", status_code=400)
            app.tailored_resume_id = tailored_resume_id

        if cover_letter_id is not None:
            letter = self.db.get(CoverLetter, cover_letter_id)
            if letter is None or letter.candidate_id != app.candidate_id or letter.job_id != app.job_id:
                raise AppError("Selected cover letter does not belong to this candidate and job.", status_code=400)
            app.cover_letter_id = cover_letter_id

        from app.config import get_settings
        storage_root = get_settings().generated_docs_dir.resolve()

        def resolve_generated_document(document_type: str, source_record_id: int) -> Path:
            doc = self.db.scalar(
                select(GeneratedDocument)
                .where(
                    GeneratedDocument.candidate_id == app.candidate_id,
                    GeneratedDocument.job_id == app.job_id,
                    GeneratedDocument.document_type == document_type,
                    GeneratedDocument.source_record_id == source_record_id,
                )
                .order_by(GeneratedDocument.created_at.desc())
            )
            if doc is None:
                raise AppError(f"No generated {document_type.replace('_', ' ')} file exists for this application.", status_code=400)
            path = Path(doc.file_path).resolve()
            if not path.is_relative_to(storage_root) or path.suffix.lower() not in {".pdf", ".docx"}:
                raise AppError("Generated document path is outside the permitted private document storage.", status_code=400)
            if path.name != doc.stored_filename or not path.is_file():
                raise AppError("Generated document is missing or its storage metadata is inconsistent.", status_code=400)
            if doc.file_format.lower() != path.suffix.lstrip("."):
                raise AppError("Generated document format does not match its stored file.", status_code=400)
            return path

        resume_path = (
            resolve_generated_document("tailored_resume", app.tailored_resume_id)
            if app.tailored_resume_id else None
        )
        cover_path = (
            resolve_generated_document("cover_letter", app.cover_letter_id)
            if app.cover_letter_id else None
        )

        run = AutomationRun(
            application_id=app.id,
            status="running",
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)

        field_values = {
            f.field_name: f.mapped_value
            for f in app.fields
            if f.mapped_value and f.mapped_value.strip()
        }
        try:
            result = await fill_application_form(
                url=app.application_url,
                field_values=field_values,
                resume_path=resume_path,
                cover_letter_path=cover_path,
                application_id=app.id,
            )
        except Exception:
            self.db.rollback()
            failed_run = self.db.get(AutomationRun, run.id)
            failed_app = self.get_application(application_id)
            if failed_run is not None:
                failed_run.status = "failed"
                failed_run.error_message = "Form filling failed unexpectedly; no final submit action was performed."
                failed_run.finished_at = datetime.now(timezone.utc)
            failed_app.status = "failed"
            self.db.commit()
            return self.get_application(application_id)

        run.finished_at = datetime.now(timezone.utc)
        previous_status = self._canonical_status(app.status)
        if result.paused:
            run.status = "paused"
            run.pause_reason = result.pause_reason
            app.status = "paused"
        else:
            run.status = "completed"
            if result.warnings:
                run.pause_reason = " | ".join(result.warnings)
            app.status = "ready_for_review"

        self._record_event(
            app, previous_status, self._canonical_status(app.status), "system",
            "Browser automation paused." if result.paused else "Application form filled and left open for candidate review."
        )
        self.db.add(run)
        self.db.add(app)
        self.db.commit()
        return self.get_application(app.id)

    async def get_browser_session(self, application_id: int) -> dict:
        self.get_application(application_id)
        return await get_browser_session_status(application_id)

    async def close_browser(self, application_id: int) -> dict:
        self.get_application(application_id)
        return await close_browser_session(application_id)

    async def sync_browser_form(self, application_id: int) -> Application:
        app = self.get_application(application_id)
        values = await read_browser_form_values(application_id)
        if not values:
            raise AppError("No active browser form values were available to save.", status_code=409)
        for field in app.fields:
            if field.field_name in values:
                field.mapped_value = values[field.field_name] or None
                field.value_source = "browser_reviewed"
                field.needs_manual_input = not bool(field.mapped_value)
                self.db.add(field)
        self.db.commit()
        return self.get_application(application_id)

    def approve_and_record_submission(
        self, application_id: int, payload: ApplicationSubmitApproval
    ) -> Application:
        if not payload.approved:
            raise AppError("Explicit candidate approval is required.", status_code=400)
        app = self.get_application(application_id)
        if self._canonical_status(app.status) != "Ready for Review" or not app.fields:
            raise AppError("Inspect the application form and review detected fields before recording a submission attempt.", status_code=409)
        missing_required = [
            f.field_label for f in app.fields if f.is_required and not (f.mapped_value or "").strip()
        ]
        if missing_required:
            raise AppError(
                f"Cannot submit with missing required fields: {', '.join(missing_required)}",
                status_code=400,
            )

        # This endpoint does not submit a website form. It records the candidate's
        # manual report only; without independently captured site confirmation,
        # the application must remain unconfirmed.
        app.confirmation_reference = (
            payload.confirmation_reference.strip()
            if payload.confirmation_reference and payload.confirmation_reference.strip()
            else None
        )
        previous_status = self._canonical_status(app.status)
        app.status = "unconfirmed"
        self.db.add(app)
        self._record_event(app, previous_status, "Unconfirmed", "manual", "Candidate reported a manual submission attempt; no independent confirmation was captured.")
        self.db.commit()
        return self.get_application(app.id)

    @staticmethod
    def _map_field_to_profile(name: str, label: str, profile) -> Tuple[Optional[str], str, bool]:
        key = f"{name} {label}".lower()
        if "email" in key:
            return profile.email, "verified_profile" if profile.email else "unmapped", not bool(profile.email)
        if "phone" in key or "mobile" in key:
            return profile.phone, "verified_profile" if profile.phone else "unmapped", not bool(profile.phone)
        if "linkedin" in key:
            return profile.linkedin_url, "verified_profile" if profile.linkedin_url else "unmapped", not bool(profile.linkedin_url)
        if "github" in key:
            return profile.github_url, "verified_profile" if profile.github_url else "unmapped", not bool(profile.github_url)
        if "portfolio" in key or "website" in key:
            return profile.portfolio_url, "verified_profile" if profile.portfolio_url else "unmapped", not bool(profile.portfolio_url)
        if "name" in key and "company" not in key:
            return profile.full_name or None, "verified_profile" if profile.full_name else "unmapped", not bool(profile.full_name)
        if "location" in key or "city" in key:
            loc = profile.location or profile.preferred_location
            return loc, "verified_profile" if loc else "unmapped", not bool(loc)
        return None, "unmapped", True


    @staticmethod
    def _canonical_status(value: str) -> str:
        aliases = {
            "preparing": "Preparing", "ready_for_review": "Ready for Review",
            "ready for review": "Ready for Review", "applied": "Applied",
            "assessment": "Assessment", "interview": "Interview", "offer": "Offer",
            "rejected": "Rejected", "withdrawn": "Withdrawn",
            "unconfirmed": "Unconfirmed", "expired": "Expired", "failed": "Failed",
            "paused": "Ready for Review", "submitted": "Unconfirmed",
        }
        return aliases.get((value or "").strip().lower(), value)

    def _record_event(self, app: Application, previous: Optional[str], new: str,
                      source: str = "manual", note: Optional[str] = None) -> None:
        self.db.add(ApplicationEvent(
            application_id=app.id,
            previous_status=previous,
            new_status=new,
            change_source=source,
            note=(note[:4000] if note else None),
        ))

    def get_stats(self) -> dict:
        apps = self.list_applications()
        counts = {}
        for app in apps:
            status = self._canonical_status(app.status)
            counts[status] = counts.get(status, 0) + 1
        return {
            "total": len(apps),
            "preparing": counts.get("Preparing", 0),
            "ready_for_review": counts.get("Ready for Review", 0),
            "applied": counts.get("Applied", 0),
            "assessment": counts.get("Assessment", 0),
            "interview": counts.get("Interview", 0),
            "offer": counts.get("Offer", 0),
            "rejected": counts.get("Rejected", 0),
            "withdrawn": counts.get("Withdrawn", 0),
            "unconfirmed": counts.get("Unconfirmed", 0),
            "expired": counts.get("Expired", 0),
            "failed": counts.get("Failed", 0),
        }

    def update_status(self, application_id: int, payload) -> Application:
        app = self.get_application(application_id)
        target = self._canonical_status(payload.status)
        allowed = {
            "Preparing": {"Ready for Review", "Failed", "Withdrawn", "Expired"},
            "Ready for Review": {"Unconfirmed", "Applied", "Failed", "Withdrawn", "Expired"},
            "Unconfirmed": {"Applied", "Assessment", "Interview", "Rejected", "Withdrawn", "Expired"},
            "Applied": {"Assessment", "Interview", "Offer", "Rejected", "Withdrawn", "Expired"},
            "Assessment": {"Interview", "Offer", "Rejected", "Withdrawn", "Expired"},
            "Interview": {"Offer", "Rejected", "Withdrawn", "Expired"},
            "Offer": {"Rejected", "Withdrawn"},
            "Rejected": set(), "Withdrawn": set(), "Expired": set(), "Failed": {"Preparing", "Withdrawn"},
        }
        current = self._canonical_status(app.status)
        if target not in allowed:
            raise AppError("Unsupported application status.", status_code=400)
        if target == current:
            return app
        if target not in allowed.get(current, set()):
            raise AppError(f"Invalid status transition: {current} → {target}.", status_code=409)
        app.status = target
        if target == "Applied" and app.submitted_at is None:
            app.submitted_at = datetime.now(timezone.utc)
        self._record_event(app, current, target, "manual", getattr(payload, "note", None))
        self.db.commit()
        return self.get_application(application_id)

    def update_follow_up(self, application_id: int, payload) -> Application:
        app = self.get_application(application_id)
        value = payload.next_follow_up_at
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        app.next_follow_up_at = value
        supplied = getattr(payload, "model_fields_set", set())
        if "recruiter_name" in supplied:
            app.recruiter_name = payload.recruiter_name
        if "recruiter_email" in supplied:
            app.recruiter_email = payload.recruiter_email
        if "interview_date" in supplied:
            app.interview_date = payload.interview_date
        self._record_event(app, app.status, app.status, "manual", "Follow-up details updated.")
        self.db.commit()
        return self.get_application(application_id)

    def add_note(self, application_id: int, content: str) -> Application:
        app = self.get_application(application_id)
        clean = (content or "").strip()
        if not clean or len(clean) > 10000:
            raise AppError("Note must contain 1–10,000 characters.", status_code=400)
        profile = self.profile_service.get_or_create_profile()
        self.db.add(ApplicationNote(application_id=app.id, candidate_id=profile.id, content=clean))
        self._record_event(app, app.status, app.status, "manual", "Application note added.")
        self.db.commit()
        return self.get_application(application_id)

    def delete_note(self, application_id: int, note_id: int) -> Application:
        app = self.get_application(application_id)
        profile = self.profile_service.get_or_create_profile()
        note = self.db.scalar(select(ApplicationNote).where(
            ApplicationNote.id == note_id,
            ApplicationNote.application_id == app.id,
            ApplicationNote.candidate_id == profile.id,
        ))
        if note is None:
            raise NotFoundError("Application note not found.")
        self.db.delete(note)
        self._record_event(app, app.status, app.status, "manual", "Application note deleted.")
        self.db.commit()
        return self.get_application(application_id)

    async def upload_proof(self, application_id: int, upload: UploadFile, proof_type: str) -> Application:
        app = self.get_application(application_id)
        allowed = {".png": ("image/png", bytes.fromhex("89504e470d0a1a0a")),
                   ".jpg": ("image/jpeg", bytes.fromhex("ffd8ff")),
                   ".jpeg": ("image/jpeg", bytes.fromhex("ffd8ff")),
                   ".webp": ("image/webp", b"RIFF"),
                   ".pdf": ("application/pdf", b"%PDF-")}
        filename = Path(upload.filename or "evidence").name
        suffix = Path(filename).suffix.lower()
        if suffix not in allowed:
            raise AppError("Only PNG, JPG, JPEG, WEBP, and PDF evidence files are allowed.", status_code=400)
        data = await upload.read(10 * 1024 * 1024 + 1)
        if not data or len(data) > 10 * 1024 * 1024:
            raise AppError("Evidence file must be between 1 byte and 10 MB.", status_code=400)
        expected_mime, signature = allowed[suffix]
        if not data.startswith(signature):
            raise AppError("File content does not match its extension.", status_code=400)
        if suffix == ".webp" and data[8:12] != b"WEBP":
            raise AppError("Invalid WEBP file signature.", status_code=400)
        settings = __import__("app.config", fromlist=["get_settings"]).get_settings()
        root = settings.proofs_dir.resolve()
        root.mkdir(parents=True, exist_ok=True)
        stored = f"{uuid.uuid4().hex}{suffix}"
        destination = (root / stored).resolve()
        if not destination.is_relative_to(root):
            raise AppError("Invalid evidence storage path.", status_code=400)
        destination.write_bytes(data)
        self.db.add(ApplicationProof(
            application_id=app.id, proof_type=(proof_type or "other")[:64],
            original_filename=filename[:255], file_path=str(destination),
            file_size=len(data), mime_type=expected_mime,
        ))
        self._record_event(app, app.status, app.status, "manual", "Supporting evidence uploaded.")
        self.db.commit()
        return self.get_application(application_id)

    def get_proof_path(self, proof_id: int) -> Path:
        profile = self.profile_service.get_or_create_profile()
        proof = self.db.scalar(
            select(ApplicationProof)
            .join(Application, Application.id == ApplicationProof.application_id)
            .where(ApplicationProof.id == proof_id, Application.candidate_id == profile.id)
        )
        if proof is None:
            raise NotFoundError("Application evidence not found.")
        root = __import__("app.config", fromlist=["get_settings"]).get_settings().proofs_dir.resolve()
        path = Path(proof.file_path).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise NotFoundError("Application evidence file not found.")
        return path
