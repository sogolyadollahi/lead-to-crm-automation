from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Lead
from app.schemas import LeadCreate, LeadRead, LeadStatus, LeadUpdate


router = APIRouter(prefix="/leads", tags=["Leads"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=LeadRead,
    status_code=status.HTTP_201_CREATED,
)
def create_lead(payload: LeadCreate, db: DbSession) -> Lead:
    lead = Lead(**payload.model_dump())
    db.add(lead)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A lead with this email already exists.",
        ) from exc
    db.refresh(lead)
    return lead


@router.get("", response_model=list[LeadRead])
def list_leads(
    db: DbSession,
    lead_status: Annotated[LeadStatus | None, Query(alias="status")] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[Lead]:
    statement = select(Lead).order_by(Lead.created_at.desc(), Lead.id.desc())
    if lead_status is not None:
        statement = statement.where(Lead.status == lead_status)
    return list(db.scalars(statement.offset(offset).limit(limit)).all())


@router.get("/{lead_id}", response_model=LeadRead)
def get_lead(lead_id: int, db: DbSession) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found.",
        )
    return lead


@router.patch("/{lead_id}", response_model=LeadRead)
def update_lead(lead_id: int, payload: LeadUpdate, db: DbSession) -> Lead:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found.",
        )

    changes = payload.model_dump(exclude_unset=True)
    updated_email = changes.get("email", lead.email)
    updated_phone = changes.get("phone", lead.phone)
    if not updated_email and not updated_phone:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A lead must have at least one contact method (email or phone).",
        )

    for field, value in changes.items():
        setattr(lead, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A lead with this email already exists.",
        ) from exc
    db.refresh(lead)
    return lead


@router.delete("/{lead_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(lead_id: int, db: DbSession) -> Response:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found.",
        )
    db.delete(lead)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
