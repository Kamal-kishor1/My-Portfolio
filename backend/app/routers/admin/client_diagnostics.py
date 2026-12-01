"""TEMPORARY proxy diagnostic. Remove after the Render forwarding audit."""

from fastapi import APIRouter, Depends, Request

from app.core.rate_limit import get_client_ip
from app.dependencies.auth import require_role
from app.models.user import User

router = APIRouter(prefix="/admin/diagnostics", tags=["admin:temporary-diagnostics"])


@router.get("/client-ip")
def client_ip_diagnostic(
    request: Request,
    current_user: User = Depends(require_role("admin")),
):
    """Expose request IP resolution only to admins, temporarily, for proxy debugging."""
    forwarded_for = request.headers.get("x-forwarded-for")
    entries = [part.strip() for part in forwarded_for.split(",") if part.strip()] if forwarded_for else []
    return {
        "resolved_client_ip": get_client_ip(request),
        "x_forwarded_for": forwarded_for,
        "x_forwarded_for_entry_count": len(entries),
        "cf_connecting_ip": request.headers.get("cf-connecting-ip"),
        "x_real_ip": request.headers.get("x-real-ip"),
        "forwarded": request.headers.get("forwarded"),
    }
