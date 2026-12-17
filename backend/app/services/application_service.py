from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.automation.playwright_runner import inspect_application_form
from app.core.exceptions import AppError, NotFoundError
from app.models.application import Application, ApplicationField, AutomationRun
from app.models.job import Job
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
            .options(joinedload(Application.fields), joinedload(Application.runs))
            .where(Application.candidate_id == profile.id, Application.job_id == job_id)
        )
        if existing is not None:
            return existing

        app = Application(
            candidate_id=profile.id,
            job_id=job.id,
            tailored_resume_id=tailored_resume_id,
            cover_letter_id=cover_letter_id,
            application_url=job.application_url,
            status="preparing",
        )
        self.db.add(app)
        self.db.commit()
        return self.get_application(app.id)

    def list_applications(self) -> List[Application]:
        profile = self.profile_service.get_or_create_profile()
        stmt = (
            select(Application)
            .options(joinedload(Application.fields), joinedload(Application.runs))
            .where(Application.candidate_id == profile.id)
            .order_by(Application.created_at.desc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_application(self, application_id: int) -> Application:
        profile = self.profile_service.get_or_create_profile()
        stmt = (
            select(Application)
            .options(joinedload(Application.fields), joinedload(Application.runs))
            .where(Application.id == application_id, Application.candidate_id == profile.id)
        )
        app = self.db.scalar(stmt)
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

        result = await inspect_application_form(app.application_url)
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
        app.status = "ready_for_review"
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

    def approve_and_record_submission(
        self, application_id: int, payload: ApplicationSubmitApproval
    ) -> Application:
        if not payload.approved:
            raise AppError("Explicit candidate approval is required.", status_code=400)
        app = self.get_application(application_id)
        missing_required = [
            f.field_label for f in app.fields if f.is_required and not (f.mapped_value or "").strip()
        ]
        if missing_required:
            raise AppError(
                f"Cannot submit with missing required fields: {', '.join(missing_required)}",
                status_code=400,
            )

        app.submitted_at = datetime.now(timezone.utc)
        if payload.confirmation_reference and payload.confirmation_reference.strip():
            app.confirmation_reference = payload.confirmation_reference.strip()
            app.status = "submitted"
        else:
            app.status = "unconfirmed"
        self.db.add(app)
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
