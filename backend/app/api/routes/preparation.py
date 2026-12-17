from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.preparation import (
    CoverLetterCreate,
    CoverLetterResponse,
    CoverLetterUpdate,
    GeneratedDocumentResponse,
    TailoredResumeCreate,
    TailoredResumeResponse,
    TailoredResumeUpdate,
)
from app.services.preparation_service import PreparationService

router = APIRouter(prefix="/preparation", tags=["Application Preparation"])


@router.post("/tailored-resumes", response_model=TailoredResumeResponse)
def generate_tailored_resume(
    payload: TailoredResumeCreate,
    db: Session = Depends(get_db),
) -> TailoredResumeResponse:
    return PreparationService(db).generate_tailored_resume(
        job_id=payload.job_id,
        original_resume_id=payload.original_resume_id,
    )


@router.get("/tailored-resumes", response_model=List[TailoredResumeResponse])
def list_tailored_resumes(
    job_id: Optional[int] = None,
    db: Session = Depends(get_db),
) -> List[TailoredResumeResponse]:
    return PreparationService(db).list_tailored_resumes(job_id=job_id)


@router.get("/tailored-resumes/{tailored_id}", response_model=TailoredResumeResponse)
def get_tailored_resume(
    tailored_id: int, db: Session = Depends(get_db)
) -> TailoredResumeResponse:
    return PreparationService(db).get_tailored_resume(tailored_id)


@router.put("/tailored-resumes/{tailored_id}", response_model=TailoredResumeResponse)
def update_tailored_resume(
    tailored_id: int,
    payload: TailoredResumeUpdate,
    db: Session = Depends(get_db),
) -> TailoredResumeResponse:
    return PreparationService(db).update_tailored_resume(
        tailored_id, payload.content_json
    )


@router.post(
    "/tailored-resumes/{tailored_id}/export",
    response_model=GeneratedDocumentResponse,
)
def export_tailored_resume(
    tailored_id: int,
    file_format: str = Query(default="pdf", pattern="^(pdf|docx)$"),
    db: Session = Depends(get_db),
) -> GeneratedDocumentResponse:
    return PreparationService(db).export_tailored_resume(tailored_id, file_format)


@router.post("/cover-letters", response_model=CoverLetterResponse)
def generate_cover_letter(
    payload: CoverLetterCreate,
    db: Session = Depends(get_db),
) -> CoverLetterResponse:
    return PreparationService(db).generate_cover_letter(job_id=payload.job_id)


@router.get("/cover-letters", response_model=List[CoverLetterResponse])
def list_cover_letters(
    job_id: Optional[int] = None,
    db: Session = Depends(get_db),
) -> List[CoverLetterResponse]:
    return PreparationService(db).list_cover_letters(job_id=job_id)


@router.put("/cover-letters/{cover_letter_id}", response_model=CoverLetterResponse)
def update_cover_letter(
    cover_letter_id: int,
    payload: CoverLetterUpdate,
    db: Session = Depends(get_db),
) -> CoverLetterResponse:
    return PreparationService(db).update_cover_letter(cover_letter_id, payload.content)


@router.post(
    "/cover-letters/{cover_letter_id}/export",
    response_model=GeneratedDocumentResponse,
)
def export_cover_letter(
    cover_letter_id: int,
    file_format: str = Query(default="pdf", pattern="^(pdf|docx)$"),
    db: Session = Depends(get_db),
) -> GeneratedDocumentResponse:
    return PreparationService(db).export_cover_letter(cover_letter_id, file_format)


@router.get("/documents", response_model=List[GeneratedDocumentResponse])
def list_generated_documents(
    job_id: Optional[int] = None,
    db: Session = Depends(get_db),
) -> List[GeneratedDocumentResponse]:
    return PreparationService(db).list_generated_documents(job_id=job_id)


@router.get("/documents/{document_id}/download")
def download_generated_document(
    document_id: int,
    db: Session = Depends(get_db),
) -> FileResponse:
    path = PreparationService(db).get_document_path(document_id)
    return FileResponse(path=str(path), filename=path.name)
