"""Per-account login backoff, keyed without storing submitted email addresses."""

import hashlib
import hmac
import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.admin_login_throttle import AdminLoginThrottle

BASE_DELAY_SECONDS = 1
MAX_DELAY_SECONDS = 30
COUNTER_RETENTION_DAYS = 30


def email_identifier(email: str) -> str:
    normalized = email.strip().casefold().encode("utf-8")
    key = settings.secret_key.encode("utf-8")
    return hmac.new(key, normalized, hashlib.sha256).hexdigest()


def failure_delay_seconds(failures: int) -> int:
    if failures <= 0:
        return 0
    return min(BASE_DELAY_SECONDS * (2 ** (failures - 1)), MAX_DELAY_SECONDS)


def retry_after_seconds(db: Session, email: str) -> int:
    now = datetime.now(timezone.utc)
    key = email_identifier(email)
    record = db.get(AdminLoginThrottle, key)
    if not record:
        return 0
    if record.last_failed_at < now - timedelta(days=COUNTER_RETENTION_DAYS):
        db.delete(record)
        db.commit()
        return 0
    if not record.blocked_until:
        return 0
    blocked_until = record.blocked_until
    if blocked_until.tzinfo is None:
        blocked_until = blocked_until.replace(tzinfo=timezone.utc)
    return max(0, math.ceil((blocked_until - now).total_seconds()))


def record_failed_login(db: Session, email: str) -> None:
    now = datetime.now(timezone.utc)
    key = email_identifier(email)
    table = AdminLoginThrottle.__table__
    db.execute(
        delete(AdminLoginThrottle).where(
            AdminLoginThrottle.last_failed_at < now - timedelta(days=COUNTER_RETENTION_DAYS)
        )
    )
    statement = (
        insert(AdminLoginThrottle)
        .values(email_hash=key, failures=1, last_failed_at=now)
        .on_conflict_do_update(
            index_elements=[AdminLoginThrottle.email_hash],
            set_={
                "failures": table.c.failures + 1,
                "last_failed_at": now,
            },
        )
        .returning(AdminLoginThrottle.failures)
    )
    failures = db.execute(statement).scalar_one()
    blocked_until = now + timedelta(seconds=failure_delay_seconds(failures))
    db.execute(
        update(AdminLoginThrottle)
        .where(AdminLoginThrottle.email_hash == key)
        .values(blocked_until=blocked_until)
    )
    db.commit()


def reset_failed_logins(db: Session, email: str) -> None:
    db.execute(delete(AdminLoginThrottle).where(AdminLoginThrottle.email_hash == email_identifier(email)))
    db.commit()
