import ipaddress

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

# Keyed by client IP and applied to authentication and public write endpoints.
# SlowAPI's default memory storage is process-local; configure shared storage
# before running multiple API instances.


def get_client_ip(request: Request) -> str:
    """Resolve the client IP before the configured number of trusted proxies."""
    if settings.trusted_proxy_hops > 0:
        forwarded_for = request.headers.get("x-forwarded-for", "")
        forwarded_ips = [value.strip() for value in forwarded_for.split(",") if value.strip()]
        # The direct peer is one of the trusted hops but is not repeated in
        # X-Forwarded-For, so skip one fewer entry than the configured count.
        client_index = len(forwarded_ips) - settings.trusted_proxy_hops
        if client_index >= 0:
            forwarded_ip = forwarded_ips[client_index]
            try:
                return str(ipaddress.ip_address(forwarded_ip))
            except ValueError:
                pass
    return get_remote_address(request)


limiter = Limiter(key_func=get_client_ip)
