from sqlalchemy import Column, DateTime, Index, Integer, String

from app.core.database import Base


class AdminLoginThrottle(Base):
    __tablename__ = "admin_login_throttles"
    __table_args__ = (Index("ix_admin_login_throttles_last_failed_at", "last_failed_at"),)

    email_hash = Column(String(64), primary_key=True)
    failures = Column(Integer, nullable=False, default=0)
    blocked_until = Column(DateTime(timezone=True), nullable=True)
    last_failed_at = Column(DateTime(timezone=True), nullable=False)
