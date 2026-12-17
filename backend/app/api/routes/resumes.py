from typing import List

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.resume import ResumeParsedDataResponse, ResumeResponse
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ResumeResponse:
    service = ResumeService(db)
    return await service.upload_resume(file)


@router.get("", response_model=List[ResumeResponse])
def list_resumes(db: Session = Depends(get_db)) -> List[ResumeResponse]:
    service = ResumeService(db)
    return service.list_resumes()


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(resume_id: int, db: Session = Depends(get_db)) -> ResumeResponse:
    service = ResumeService(db)
    return service.get_resume(resume_id)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: int, db: Session = Depends(get_db)) -> None:
    service = ResumeService(db)
    service.delete_resume(resume_id)


@router.post("/{resume_id}/parse", response_model=ResumeResponse)
def parse_resume(resume_id: int, db: Session = Depends(get_db)) -> ResumeResponse:
    service = ResumeService(db)
    return service.parse_resume(resume_id)


@router.get("/{resume_id}/parsed-data", response_model=ResumeParsedDataResponse)
def get_parsed_data(
    resume_id: int, db: Session = Depends(get_db)
) -> ResumeParsedDataResponse:
    service = ResumeService(db)
    resume = service.get_resume(resume_id)
    return ResumeParsedDataResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        parsing_status=resume.parsing_status,
        raw_text=resume.raw_text,
        parsed_data=resume.parsed_data,
        extraction_warnings=resume.extraction_warnings,
        error_message=resume.error_message,
        parsed_at=resume.parsed_at,
    )


@router.put("/{resume_id}/set-primary", response_model=ResumeResponse)
def set_primary_resume(resume_id: int, db: Session = Depends(get_db)) -> ResumeResponse:
    service = ResumeService(db)
    return service.set_primary(resume_id)
