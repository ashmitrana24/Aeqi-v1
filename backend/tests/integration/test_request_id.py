"""Every response carries an X-Request-ID; unhandled errors return it in the body."""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from clauseguard.api.main import create_app


@pytest.mark.integration
def test_generates_request_id(client: TestClient) -> None:
    resp = client.get("/healthz")
    rid = resp.headers.get("X-Request-ID", "")
    assert len(rid) == 32 and rid.isalnum()


@pytest.mark.integration
def test_keeps_safe_inbound_id_and_replaces_unsafe(client: TestClient) -> None:
    assert client.get("/healthz", headers={"X-Request-ID": "abc-123"}).headers["X-Request-ID"] == "abc-123"
    bad = client.get("/healthz", headers={"X-Request-ID": "x\r\ninjected" + "a" * 80})
    assert bad.headers["X-Request-ID"] != "x\r\ninjected" + "a" * 80
    assert bad.headers["X-Request-ID"].isalnum()


@pytest.mark.integration
def test_unhandled_error_returns_request_id_and_logs_it(caplog: pytest.LogCaptureFixture) -> None:
    app = create_app()
    # create_app() resets root handlers; put pytest's capture handler back.
    logging.getLogger().addHandler(caplog.handler)

    @app.get("/boom")
    def _boom() -> None:
        raise RuntimeError("secret internals")

    with caplog.at_level(logging.ERROR), TestClient(app, raise_server_exceptions=False) as c:
        resp = c.get("/boom", headers={"X-Request-ID": "trace-1"})

    assert resp.status_code == 500
    body = resp.json()
    assert body["error"] == "internal_error"
    assert "secret internals" not in resp.text
    assert "trace-1" in body["detail"]
    assert any(getattr(r, "request_id", None) == "trace-1" for r in caplog.records)
