"""API docs must not be served on shared deployments."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app
from clauseguard.config import reset_settings

DOC_PATHS = ("/docs", "/redoc", "/openapi.json")


def _client(monkeypatch: pytest.MonkeyPatch, env: str) -> TestClient:
    monkeypatch.setenv("ENV", env)
    monkeypatch.setenv("SECRET_KEY", "x" * 48)
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://aeqi.example.com")
    monkeypatch.setenv("MAIL_BACKEND", "console")
    reset_settings()
    return TestClient(create_app())


@pytest.mark.parametrize("env", ["production", "beta", "staging"])
def test_docs_hidden_on_shared_deployments(monkeypatch: pytest.MonkeyPatch, env: str) -> None:
    client = _client(monkeypatch, env)
    try:
        for path in DOC_PATHS:
            assert client.get(path).status_code == 404, path
    finally:
        reset_settings()


def test_docs_available_in_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, "dev")
    try:
        assert client.get("/openapi.json").status_code == 200
    finally:
        reset_settings()
