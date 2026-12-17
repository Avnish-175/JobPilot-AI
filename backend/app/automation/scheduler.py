import logging
from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.database import SessionLocal
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)
_scheduler: BackgroundScheduler | None = None


def _run_reminder_job() -> None:
    db = SessionLocal()
    try:
        created = NotificationService(db).generate_alerts_and_reminders()
        logger.info("JobPilot notification cycle completed; created=%s", created)
    except Exception:
        db.rollback()
        logger.exception("JobPilot notification cycle failed")
    finally:
        db.close()


def start_scheduler() -> None:
    """Start the in-process scheduler once for a single-worker local deployment."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        return

    scheduler = BackgroundScheduler(timezone=timezone.utc)
    scheduler.add_job(
        _run_reminder_job,
        "interval",
        hours=6,
        id="jobpilot_alerts_and_reminders",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600,
        next_run_time=datetime.now(timezone.utc),
    )
    scheduler.start()
    _scheduler = scheduler
    logger.info("JobPilot notification scheduler started")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("JobPilot notification scheduler stopped")
