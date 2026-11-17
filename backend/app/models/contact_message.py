from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, func

from app.core.database import Base


class ContactMessage(Base):
    __tablename__ = "contact_messages"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    reply_status = Column(String(16), nullable=False, default="unreplied", server_default="unreplied")
    reply_claim_id = Column(String(36), nullable=True)
    reply_claimed_at = Column(DateTime(timezone=True), nullable=True)
    replied_at = Column(DateTime(timezone=True), nullable=True)
    reply_provider_id = Column(String(255), nullable=True)
