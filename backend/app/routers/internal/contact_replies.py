"""Private contact-reply coordination endpoints for n8n."""
import hmac
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.contact_message import ContactMessage

router = APIRouter(prefix="/internal/contact-replies", tags=["internal:contact-replies"])


def require_n8n_api_key(x_n8n_api_key: str | None = Header(default=None)) -> None:
    configured_key = settings.n8n_api_key.get_secret_value()
    if not configured_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Contact reply integration is not configured",
        )
    if not x_n8n_api_key or not hmac.compare_digest(x_n8n_api_key, configured_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid service credentials")


class ReplyClaimOut(BaseModel):
    contact_id: int
    claim_id: UUID
    name: str
    email: EmailStr
    status: Literal["sending"]

    model_config = ConfigDict(from_attributes=True)


class ReplyResultIn(BaseModel):
    claim_id: UUID
    outcome: Literal["sent", "failed"]
    provider_message_id: str | None = Field(default=None, max_length=255)


class ReplyResultOut(BaseModel):
    contact_id: int
    status: Literal["sent", "failed"]
    replied_at: datetime | None
    provider_message_id: str | None


@router.post(
    "/{contact_id}/claim",
    response_model=ReplyClaimOut,
    dependencies=[Depends(require_n8n_api_key)],
)
def claim_contact_reply(contact_id: int, claim_id: UUID, db: Session = Depends(get_db)):
    """Atomically reserve an unreplied message; only the winner may attempt delivery."""
    now = datetime.now(timezone.utc)
    result = db.execute(
        update(ContactMessage)
        .where(ContactMessage.id == contact_id, ContactMessage.reply_status == "unreplied")
        .values(
            reply_status="sending",
            reply_claim_id=str(claim_id),
            reply_claimed_at=now,
        )
    )
    if result.rowcount != 1:
        exists = db.query(ContactMessage.id).filter(ContactMessage.id == contact_id).first()
        db.rollback()
        if not exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact message not found")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Contact reply is already claimed or completed",
        )

    message = db.query(ContactMessage).filter(ContactMessage.id == contact_id).one()
    db.commit()
    return {
        "contact_id": message.id,
        "claim_id": claim_id,
        "name": message.name,
        "email": message.email,
        "status": "sending",
    }


@router.post(
    "/{contact_id}/result",
    response_model=ReplyResultOut,
    dependencies=[Depends(require_n8n_api_key)],
)
def record_contact_reply_result(
    contact_id: int,
    payload: ReplyResultIn,
    db: Session = Depends(get_db),
):
    message = db.query(ContactMessage).filter(ContactMessage.id == contact_id).first()
    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact message not found")

    claim_id = str(payload.claim_id)
    if message.reply_claim_id != claim_id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Reply claim does not match")

    # Result callbacks are safe to retry after a network timeout.
    if message.reply_status == payload.outcome:
        return {
            "contact_id": message.id,
            "status": message.reply_status,
            "replied_at": message.replied_at,
            "provider_message_id": message.reply_provider_id,
        }
    if message.reply_status != "sending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Contact reply is not in sending state")

    replied_at = datetime.now(timezone.utc) if payload.outcome == "sent" else None
    result = db.execute(
        update(ContactMessage)
        .where(
            ContactMessage.id == contact_id,
            ContactMessage.reply_claim_id == claim_id,
            ContactMessage.reply_status == "sending",
        )
        .values(
            reply_status=payload.outcome,
            replied_at=replied_at,
            reply_provider_id=payload.provider_message_id if payload.outcome == "sent" else None,
        )
    )
    if result.rowcount != 1:
        db.rollback()
        current = db.query(ContactMessage).filter(ContactMessage.id == contact_id).first()
        if current and current.reply_claim_id == claim_id and current.reply_status == payload.outcome:
            return {
                "contact_id": current.id,
                "status": current.reply_status,
                "replied_at": current.replied_at,
                "provider_message_id": current.reply_provider_id,
            }
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Contact reply result was already recorded")
    db.commit()
    message = db.query(ContactMessage).filter(ContactMessage.id == contact_id).one()
    return {
        "contact_id": message.id,
        "status": message.reply_status,
        "replied_at": message.replied_at,
        "provider_message_id": message.reply_provider_id,
    }
