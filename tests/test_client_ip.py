import pytest
from pydantic import ValidationError
from starlette.requests import Request

from app.core.config import Settings
from app.core.security import client_ip


def make_request(forwarded: str | None, peer: str = "10.0.0.9") -> Request:
    headers = [(b"x-forwarded-for", forwarded.encode())] if forwarded is not None else []
    return Request({"type": "http", "headers": headers, "client": (peer, 1234)})


def test_without_hops_ignores_forwarded_header():
    assert client_ip(make_request("1.1.1.1"), 0) == "10.0.0.9"


def test_one_hop_reads_ip_appended_by_proxy():
    # O cliente forjou 1.1.1.1; o Cloud Run acrescentou o IP real no fim
    assert client_ip(make_request("1.1.1.1, 203.0.113.7"), 1) == "203.0.113.7"


def test_two_hops_skips_load_balancer_ip():
    assert client_ip(make_request("1.1.1.1, 203.0.113.7, 35.191.0.1"), 2) == "203.0.113.7"


def test_short_or_missing_header_falls_back_to_peer():
    assert client_ip(make_request("203.0.113.7"), 2) == "10.0.0.9"
    assert client_ip(make_request(None), 1) == "10.0.0.9"


def test_trusted_proxies_and_hops_are_exclusive(settings):
    with pytest.raises(ValidationError):
        Settings(**{**settings.model_dump(), "trusted_proxies": ["127.0.0.1"], "forwarded_ip_hops": 1})
