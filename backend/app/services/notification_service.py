from datetime import datetime, timedelta, timezone
from typing import List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.application import Application, ApplicationEvent
from app.models.job_match import JobMatch
from app.models.notification import Notification, NotificationPreference
from app.schemas.notification import NotificationPreferenceUpdate
from app.services.candidate_profile_service import CandidateProfileService

INACTIVE_APP_STATUSES = {"withdrawn", "rejected", "expired", "failed"}


class NotificationService:
    """Manages notifications, preferences, job alerts, and application reminders."""

    def __init__(self, db: Session):
        self.db = db
        self.profile_service = CandidateProfileService(db)

    def get_or_create_preferences(self) -> NotificationPreference:
        profile = self.profile_service.get_or_create_profile()
        pref = self.db.scalar(
            select(NotificationPreference).where(
                NotificationPreference.candidate_id == profile.id
            )
        )
        if pref is None:
            pref = NotificationPreference(candidate_id=profile.id)
            self.db.add(pref)
            try:
                self.db.commit()
            except IntegrityError:
                self.db.rollback()
                pref = self.db.scalar(
                    select(NotificationPreference).where(
                        NotificationPreference.candidate_id == profile.id
                    )
                )
                if pref is None:
                    raise
            else:
                self.db.refresh(pref)
        return pref

    def update_preferences(
        self, payload: NotificationPreferenceUpdate
    ) -> NotificationPreference:
        pref = self.get_or_create_preferences()
        for field, value in payload.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(pref, field, value)
        self.db.add(pref)
        self.db.commit()
        self.db.refresh(pref)
        return pref

    def list_notifications(
        self, category: Optional[str] = None, is_read: Optional[bool] = None
    ) -> List[Notification]:
        profile = self.profile_service.get_or_create_profile()
        stmt = select(Notification).where(Notification.candidate_id == profile.id)
        if category:
            stmt = stmt.where(Notification.category == category)
        if is_read is not None:
            stmt = stmt.where(Notification.is_read.is_(is_read))
        stmt = stmt.order_by(Notification.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_unread_count(self) -> int:
        profile = self.profile_service.get_or_create_profile()
        return (
            self.db.scalar(
                select(func.count(Notification.id)).where(
                    Notification.candidate_id == profile.id,
                    Notification.is_read.is_(False),
                )
            )
            or 0
        )

    def mark_read(self, notification_id: int) -> Notification:
        profile = self.profile_service.get_or_create_profile()
        notif = self.db.get(Notification, notification_id)
        if notif is None or notif.candidate_id != profile.id:
            raise NotFoundError(f"Notification {notification_id} not found.")
        notif.is_read = True
        self.db.add(notif)
        self.db.commit()
        self.db.refresh(notif)
        return notif

    def mark_all_read(self) -> int:
        profile = self.profile_service.get_or_create_profile()
        res = self.db.execute(
            update(Notification)
            .where(
                Notification.candidate_id == profile.id,
                Notification.is_read.is_(False),
            )
            .values(is_read=True)
        )
        self.db.commit()
        return int(res.rowcount or 0)

    def delete_notification(self, notification_id: int) -> None:
        profile = self.profile_service.get_or_create_profile()
        notif = self.db.get(Notification, notification_id)
        if notif is None or notif.candidate_id != profile.id:
            raise NotFoundError(f"Notification {notification_id} not found.")
        self.db.delete(notif)
        self.db.commit()

    def _create_if_new(
        self,
        *,
        candidate_id: int,
        title: str,
        message: str,
        category: str,
        dedupe_key: str,
        related_job_id: Optional[int] = None,
        related_application_id: Optional[int] = None,
        action_url: Optional[str] = None,
    ) -> bool:
        existing = self.db.scalar(
            select(Notification.id).where(
                Notification.candidate_id == candidate_id,
                Notification.dedupe_key == dedupe_key,
            )
        )
        if existing is not None:
            return False
        if action_url and (not action_url.startswith("/") or action_url.startswith("//")):
            action_url = None
        self.db.add(
            Notification(
                candidate_id=candidate_id,
                title=title,
                message=message,
                category=category,
                dedupe_key=dedupe_key,
                related_job_id=related_job_id,
                related_application_id=related_application_id,
                action_url=action_url,
            )
        )
        try:
            self.db.commit()
        except IntegrityError:
            # The unique constraint is the final guard if two scheduler/manual
            # runs attempt to create the same notification concurrently.
            self.db.rollback()
            return False
        return True

    def generate_alerts_and_reminders(self) -> int:
        """Generate deduplicated job alerts and application/status reminders."""
        pref = self.get_or_create_preferences()
        created = 0

        if pref.job_alerts_enabled:
            matches = list(
                self.db.scalars(
                    select(JobMatch).where(
                        JobMatch.candidate_id == pref.candidate_id,
                        JobMatch.overall_score >= pref.min_match_score,
                    )
                ).all()
            )
            for match in matches:
                if self._create_if_new(
                    candidate_id=pref.candidate_id,
                    title=f"High Match ({match.overall_score}%): {match.job.title if match.job else f'Job #{match.job_id}'}",
                    message=match.matching_explanation or "Matched your verified profile.",
                    category="High-match job alerts",
                    dedupe_key=f"high_match:{match.job_id}",
                    related_job_id=match.job_id,
                    action_url="/matches",
                ):
                    created += 1

        if pref.status_changes_enabled:
            events = self.db.execute(
                select(ApplicationEvent, Application)
                .join(Application, Application.id == ApplicationEvent.application_id)
                .where(Application.candidate_id == pref.candidate_id)
                .order_by(ApplicationEvent.created_at.asc())
            ).all()
            for event, app in events:
                old_status = event.previous_status or "New"
                if self._create_if_new(
                    candidate_id=pref.candidate_id,
                    title=f"Application status: {event.new_status}",
                    message=f"Application #{app.id} changed from {old_status} to {event.new_status}.",
                    category="Application status changes",
                    dedupe_key=f"application_status_event:{event.id}",
                    related_job_id=app.job_id,
                    related_application_id=app.id,
                    action_url="/tracker",
                ):
                    created += 1

        if pref.application_reminders_enabled or pref.interview_reminders_enabled:
            now = datetime.now(timezone.utc)
            horizon = now + timedelta(hours=pref.reminder_lead_hours)
            try:
                display_timezone = ZoneInfo(pref.timezone)
            except ZoneInfoNotFoundError:
                display_timezone = timezone.utc

            apps = list(
                self.db.scalars(
                    select(Application).where(Application.candidate_id == pref.candidate_id)
                ).all()
            )
            for app in apps:
                if (app.status or "").lower() in INACTIVE_APP_STATUSES:
                    continue

                if (
                    pref.application_reminders_enabled
                    and app.next_follow_up_at
                    and app.next_follow_up_at <= horizon
                ):
                    due_label = app.next_follow_up_at.astimezone(display_timezone).strftime("%Y-%m-%d %H:%M %Z")
                    if self._create_if_new(
                        candidate_id=pref.candidate_id,
                        title=f"Follow-up Due: Application #{app.id}",
                        message=f"Scheduled follow-up: {due_label}.",
                        category="Application follow-up reminders",
                        dedupe_key=f"followup:{app.id}:{app.next_follow_up_at.isoformat()}",
                        related_job_id=app.job_id,
                        related_application_id=app.id,
                        action_url="/tracker",
                    ):
                        created += 1

                if (
                    pref.interview_reminders_enabled
                    and app.interview_date
                    and app.interview_date <= horizon
                ):
                    interview_label = app.interview_date.astimezone(display_timezone).strftime("%Y-%m-%d %H:%M %Z")
                    if self._create_if_new(
                        candidate_id=pref.candidate_id,
                        title=f"Upcoming Interview: Application #{app.id}",
                        message=f"Interview scheduled for {interview_label}.",
                        category="Upcoming interviews",
                        dedupe_key=f"interview:{app.id}:{app.interview_date.isoformat()}",
                        related_job_id=app.job_id,
                        related_application_id=app.id,
                        action_url="/tracker",
                    ):
                        created += 1

        return created
