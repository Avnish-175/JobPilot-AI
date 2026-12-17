from apscheduler.schedulers.background import BackgroundScheduler

from app.core.database import SessionLocal
from app.services.notification_service import NotificationService

_scheduler: BackgroundScheduler | None = None


def _run_reminder_job() -> None:
    db = SessionLocal()
    try:
        NotificationService(db).generate_alerts_and_reminders()
    except Exception:
        pass
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        return
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        _run_reminder_job,
        "interval",
        hours=6,
        id="jobpilot_alerts_and_reminders",
        replace_existing=True,
    )
    _scheduler.start()


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
