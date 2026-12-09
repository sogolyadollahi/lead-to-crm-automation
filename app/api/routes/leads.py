from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser
from app.db.session import get_db
from app.models import Lead, User
from app.schemas import LeadCreate, LeadRead, LeadStatus, LeadUpdate


router = APIRouter(prefix="/leads", tags=["Leads"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=LeadRead, status_code=status.HTTP_201_CREATED)
def create_lead(payload: LeadCreate, db: DbSession, user: CurrentUser) -> Lead:
    lead = Lead(**payload.model_dump(), owner_id=user.id)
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
    user: CurrentUser,
    lead_status: Annotated[LeadStatus | None, Query(alias="status")] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[Lead]:
    statement = (
        select(Lead)
        .where(Lead.owner_id == user.id)
        .order_by(Lead.created_at.desc(), Lead.id.desc())
    )
    if lead_status is not None:
        statement = statement.where(Lead.status == lead_status)
    return list(db.scalars(statement.offset(offset).limit(limit)).all())


def get_owned_lead(lead_id: int, db: Session, user: User) -> Lead:
    lead = db.scalar(
        select(Lead).where(Lead.id == lead_id, Lead.owner_id == user.id)
    )
    if lead is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found.",
        )
    return lead


@router.get("/{lead_id}", response_model=LeadRead)
def get_lead(lead_id: int, db: DbSession, user: CurrentUser) -> Lead:
    return get_owned_lead(lead_id, db, user)


@router.patch("/{lead_id}", response_model=LeadRead)
def update_lead(
    lead_id: int, payload: LeadUpdate, db: DbSession, user: CurrentUser
) -> Lead:
    lead = get_owned_lead(lead_id, db, user)
    changes = payload.model_dump(exclude_unset=True)
    if not changes.get("email", lead.email) and not changes.get("phone", lead.phone):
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
def delete_lead(lead_id: int, db: DbSession, user: CurrentUser) -> Response:
    lead = get_owned_lead(lead_id, db, user)
    db.delete(lead)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
