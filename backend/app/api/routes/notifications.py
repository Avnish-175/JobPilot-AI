from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.notification import (
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    NotificationResponse,
)
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationResponse])
def list_notifications(
    category: Optional[str] = None,
    is_read: Optional[bool] = None,
    db: Session = Depends(get_db),
) -> List[NotificationResponse]:
    return NotificationService(db).list_notifications(category=category, is_read=is_read)


@router.get("/unread-count")
def get_unread_count(db: Session = Depends(get_db)) -> dict:
    return {"unread_count": NotificationService(db).get_unread_count()}


@router.post("/generate")
def generate_notifications(db: Session = Depends(get_db)) -> dict:
    created = NotificationService(db).generate_alerts_and_reminders()
    return {"created_count": created}


@router.put("/read-all")
def mark_all_read(db: Session = Depends(get_db)) -> dict:
    updated = NotificationService(db).mark_all_read()
    return {"updated_count": updated}


@router.get("/preferences", response_model=NotificationPreferenceResponse)
def get_preferences(db: Session = Depends(get_db)) -> NotificationPreferenceResponse:
    return NotificationService(db).get_or_create_preferences()


@router.put("/preferences", response_model=NotificationPreferenceResponse)
def update_preferences(
    payload: NotificationPreferenceUpdate, db: Session = Depends(get_db)
) -> NotificationPreferenceResponse:
    return NotificationService(db).update_preferences(payload)


@router.put("/{notification_id}/read", response_model=NotificationResponse)
def mark_read(
    notification_id: int, db: Session = Depends(get_db)
) -> NotificationResponse:
    return NotificationService(db).mark_read(notification_id)


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notification(notification_id: int, db: Session = Depends(get_db)) -> None:
    NotificationService(db).delete_notification(notification_id)
