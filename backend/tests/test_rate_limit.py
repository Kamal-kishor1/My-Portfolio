from starlette.requests import Request

from app.core.config import settings
from app.core.rate_limit import get_client_ip


def make_request(headers: list[tuple[bytes, bytes]], client: tuple[str, int]) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/contact/",
            "headers": headers,
            "client": client,
            "server": ("testserver", 80),
            "scheme": "http",
            "query_string": b"",
        }
    )


def test_rate_limit_uses_client_ip_before_configured_proxy_hops(monkeypatch):
    monkeypatch.setattr(settings, "trusted_proxy_hops", 2)
    request = make_request(
        [
            (b"x-forwarded-for", b"198.51.100.99, 203.0.113.17, 10.0.0.2"),
        ],
        ("10.0.0.3", 12345),
    )

    assert get_client_ip(request) == "203.0.113.17"


def test_rate_limit_falls_back_to_socket_ip_when_forwarded_chain_is_too_short(monkeypatch):
    monkeypatch.setattr(settings, "trusted_proxy_hops", 2)
    request = make_request(
        [(b"x-forwarded-for", b"198.51.100.99")],
        ("192.0.2.44", 12345),
    )

    assert get_client_ip(request) == "192.0.2.44"


def test_rate_limit_ignores_spoofed_forwarded_header_when_trust_is_off(monkeypatch):
    monkeypatch.setattr(settings, "trusted_proxy_hops", 0)
    request = make_request(
        [
            (b"x-forwarded-for", b"198.51.100.99"),
        ],
        ("192.0.2.44", 12345),
    )

    assert get_client_ip(request) == "192.0.2.44"


def test_rate_limit_falls_back_to_socket_ip_for_invalid_forwarded_ip(monkeypatch):
    monkeypatch.setattr(settings, "trusted_proxy_hops", 1)
    request = make_request(
        [(b"x-forwarded-for", b"10.0.0.2, not-an-ip")],
        ("192.0.2.44", 12345),
    )

    assert get_client_ip(request) == "192.0.2.44"
