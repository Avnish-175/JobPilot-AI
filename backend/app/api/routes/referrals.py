from typing import List, Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.referral import (
    OutreachDraftRequest,
    OutreachUpdateRequest,
    ReferralContactCreate,
    ReferralContactResponse,
    ReferralContactUpdate,
    ReferralDiscoverRequest,
    ReferralOutreachResponse,
)
from app.services.referral_service import ReferralService

router = APIRouter(prefix="/referrals", tags=["Referral Intelligence"])


@router.post("/contacts", response_model=ReferralContactResponse, status_code=status.HTTP_201_CREATED)
def create_contact(
    payload: ReferralContactCreate, db: Session = Depends(get_db)
) -> ReferralContactResponse:
    return ReferralService(db).create_contact(payload)


@router.post("/contacts/discover", response_model=List[ReferralContactResponse])
async def discover_contacts(
    payload: ReferralDiscoverRequest, db: Session = Depends(get_db)
) -> List[ReferralContactResponse]:
    return await ReferralService(db).discover_from_public_page(payload)


@router.get("/contacts", response_model=List[ReferralContactResponse])
def list_contacts(
    company_name: Optional[str] = None,
    verification_status: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[ReferralContactResponse]:
    return ReferralService(db).list_contacts(
        company_name=company_name, verification_status=verification_status
    )


@router.get("/contacts/{contact_id}", response_model=ReferralContactResponse)
def get_contact(contact_id: int, db: Session = Depends(get_db)) -> ReferralContactResponse:
    return ReferralService(db).get_contact(contact_id)


@router.put("/contacts/{contact_id}", response_model=ReferralContactResponse)
def update_contact(
    contact_id: int, payload: ReferralContactUpdate, db: Session = Depends(get_db)
) -> ReferralContactResponse:
    return ReferralService(db).update_contact(contact_id, payload)


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(contact_id: int, db: Session = Depends(get_db)) -> None:
    ReferralService(db).delete_contact(contact_id)


@router.post("/outreach/draft", response_model=ReferralOutreachResponse)
def draft_outreach(
    payload: OutreachDraftRequest, db: Session = Depends(get_db)
) -> ReferralOutreachResponse:
    return ReferralService(db).generate_outreach(payload)


@router.get("/outreach", response_model=List[ReferralOutreachResponse])
def list_outreaches(
    contact_id: Optional[int] = None, db: Session = Depends(get_db)
) -> List[ReferralOutreachResponse]:
    return ReferralService(db).list_outreaches(contact_id=contact_id)


@router.put("/outreach/{outreach_id}", response_model=ReferralOutreachResponse)
def update_outreach(
    outreach_id: int, payload: OutreachUpdateRequest, db: Session = Depends(get_db)
) -> ReferralOutreachResponse:
    return ReferralService(db).update_outreach(outreach_id, payload)
