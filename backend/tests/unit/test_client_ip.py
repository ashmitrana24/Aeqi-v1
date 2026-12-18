"""X-Forwarded-For must only be honoured for the configured number of trusted proxies."""

from __future__ import annotations

import pytest
from starlette.requests import Request

from clauseguard.auth.rate_limit import get_client_ip
from clauseguard.config import reset_settings


def _req(xff: str | None, peer: str = "172.18.0.5") -> Request:
    headers = [(b"x-forwarded-for", xff.encode())] if xff else []
    return Request({"type": "http", "headers": headers, "client": (peer, 1234)})


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_settings()
    yield
    reset_settings()


def test_spoofed_header_ignored_without_trusted_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TRUSTED_PROXY_COUNT", raising=False)
    assert get_client_ip(_req("6.6.6.6")) == "172.18.0.5"


def test_one_trusted_proxy_uses_last_hop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_COUNT", "1")
    # attacker prepends a fake value; the trusted proxy appends the real peer last
    assert get_client_ip(_req("6.6.6.6, 203.0.113.9")) == "203.0.113.9"


def test_two_trusted_proxies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_COUNT", "2")
    assert get_client_ip(_req("6.6.6.6, 203.0.113.9, 10.0.0.1")) == "203.0.113.9"


def test_short_chain_falls_back_to_peer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRUSTED_PROXY_COUNT", "3")
    assert get_client_ip(_req("203.0.113.9")) == "172.18.0.5"
