from typing import List

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.application import (
    ApplicationCreate,
    ApplicationFieldUpdateItem,
    ApplicationResponse,
    ApplicationSubmitApproval,
    BrowserSessionResponse,
    ApplicationStatsResponse,
    ApplicationStatusUpdate,
    ApplicationFollowUpUpdate,
    ApplicationNoteCreate,
)
from app.services.application_service import ApplicationService

router = APIRouter(prefix="/applications", tags=["Application Automation"])


@router.post("", response_model=ApplicationResponse)
def create_application(
    payload: ApplicationCreate, db: Session = Depends(get_db)
) -> ApplicationResponse:
    return ApplicationService(db).create_or_get_application(
        job_id=payload.job_id,
        tailored_resume_id=payload.tailored_resume_id,
        cover_letter_id=payload.cover_letter_id,
    )


@router.get("", response_model=List[ApplicationResponse])
def list_applications(db: Session = Depends(get_db)) -> List[ApplicationResponse]:
    return ApplicationService(db).list_applications()


@router.get("/stats", response_model=ApplicationStatsResponse)
def get_application_stats(db: Session = Depends(get_db)) -> ApplicationStatsResponse:
    return ApplicationService(db).get_stats()


@router.get("/proofs/{proof_id}/download")
def download_proof(proof_id: int, db: Session = Depends(get_db)) -> FileResponse:
    path = ApplicationService(db).get_proof_path(proof_id)
    return FileResponse(path=str(path), filename=path.name)


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: int, db: Session = Depends(get_db)
) -> ApplicationResponse:
    return ApplicationService(db).get_application(application_id)


@router.post("/{application_id}/inspect", response_model=ApplicationResponse)
async def inspect_application(
    application_id: int, db: Session = Depends(get_db)
) -> ApplicationResponse:
    return await ApplicationService(db).inspect_and_map_fields(application_id)


@router.put("/{application_id}/fields", response_model=ApplicationResponse)
def update_application_fields(
    application_id: int,
    updates: List[ApplicationFieldUpdateItem],
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return ApplicationService(db).update_fields(application_id, updates)


@router.post("/{application_id}/fill", response_model=ApplicationResponse)
async def fill_application(
    application_id: int,
    tailored_resume_id: int | None = None,
    cover_letter_id: int | None = None,
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return await ApplicationService(db).fill_and_attach(
        application_id=application_id,
        tailored_resume_id=tailored_resume_id,
        cover_letter_id=cover_letter_id,
    )


@router.post("/{application_id}/submit", response_model=ApplicationResponse)
def approve_and_submit(
    application_id: int,
    payload: ApplicationSubmitApproval,
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return ApplicationService(db).approve_and_record_submission(application_id, payload)


@router.put("/{application_id}/status", response_model=ApplicationResponse)
def update_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return ApplicationService(db).update_status(application_id, payload)


@router.put("/{application_id}/follow-up", response_model=ApplicationResponse)
def update_follow_up(
    application_id: int,
    payload: ApplicationFollowUpUpdate,
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return ApplicationService(db).update_follow_up(application_id, payload)


@router.post("/{application_id}/notes", response_model=ApplicationResponse)
def add_note(
    application_id: int,
    payload: ApplicationNoteCreate,
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return ApplicationService(db).add_note(application_id, payload.content)


@router.delete("/{application_id}/notes/{note_id}", response_model=ApplicationResponse)
def delete_note(
    application_id: int,
    note_id: int,
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return ApplicationService(db).delete_note(application_id, note_id)


@router.post("/{application_id}/proofs", response_model=ApplicationResponse)
async def upload_proof(
    application_id: int,
    proof_type: str = Query(default="confirmation"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    return await ApplicationService(db).upload_proof(application_id, file, proof_type)


@router.get("/{application_id}/browser-session", response_model=BrowserSessionResponse)
async def get_application_browser_session(
    application_id: int, db: Session = Depends(get_db)
) -> BrowserSessionResponse:
    return await ApplicationService(db).get_browser_session(application_id)


@router.post("/{application_id}/browser-session/close", response_model=BrowserSessionResponse)
async def close_application_browser_session(
    application_id: int, db: Session = Depends(get_db)
) -> BrowserSessionResponse:
    return await ApplicationService(db).close_browser(application_id)


@router.post("/{application_id}/browser-session/sync", response_model=ApplicationResponse)
async def sync_application_browser_form(
    application_id: int, db: Session = Depends(get_db)
) -> ApplicationResponse:
    return await ApplicationService(db).sync_browser_form(application_id)
