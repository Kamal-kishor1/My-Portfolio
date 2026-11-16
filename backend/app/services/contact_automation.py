import logging
from datetime import datetime, timezone

import httpx

from app.core.config import settings

logger = logging.getLogger("portfolio.contact_automation")
WEBHOOK_HEADER = "Portfolio-Webhook-Secret"


def send_n8n_contact_event(
    message_id: int,
    name: str,
    visitor_email: str,
    message: str,
    created_at: datetime,
) -> None:
    """Send a saved contact message to the optional n8n workflow."""
    url = settings.n8n_contact_webhook_url.strip()
    secret = settings.n8n_contact_webhook_secret.get_secret_value()

    if not url:
        logger.info("Contact automation skipped: n8n webhook is not configured")
        return
    if not secret:
        logger.error("Contact automation skipped: n8n webhook secret is not configured")
        return

    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    else:
        created_at = created_at.astimezone(timezone.utc)

    payload = {
        "event_id": f"contact-message-{message_id}",
        "event_type": "contact.message.created",
        "schema_version": 1,
        "occurred_at": created_at.isoformat().replace("+00:00", "Z"),
        "message_id": message_id,
        "name": name,
        "email": visitor_email,
        "message": message,
    }

    try:
        response = httpx.post(
            url,
            headers={WEBHOOK_HEADER: secret},
            json=payload,
            timeout=8.0,
        )
        response.raise_for_status()
        logger.info("Contact automation delivered for message_id=%s", message_id)
    except Exception:
        # The message has already been saved; don't lose it if n8n is down.
        logger.exception(
            "Contact automation delivery failed for message_id=%s",
            message_id,
        )
