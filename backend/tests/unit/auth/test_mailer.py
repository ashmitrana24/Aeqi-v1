"""Unit tests for console/file mailer and token log redaction."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from clauseguard.auth.mailer import (
    ConsoleFileMailer,
    _load_logo_png,
    _redact_token,
    build_email_message,
)


@pytest.mark.unit
def test_token_redaction() -> None:
    text = "Please click http://localhost:3000/verify-email?token=abcdef1234567890 to verify."
    redacted = _redact_token(text)
    assert "abcdef1234567890" not in redacted
    assert "token=[REDACTED]" in redacted


@pytest.mark.unit
def test_console_file_mailer_creates_file(tmp_path: Path) -> None:
    mailer = ConsoleFileMailer(storage_dir=tmp_path)
    to_email = "test@example.com"
    token = "secret_raw_token_xyz123"

    class ListHandler(logging.Handler):
        def __init__(self) -> None:
            super().__init__()
            self.records: list[logging.LogRecord] = []

        def emit(self, record: logging.LogRecord) -> None:
            self.records.append(record)

    handler = ListHandler()
    logger = logging.getLogger("clauseguard.auth.mailer")
    logger.disabled = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    try:
        mailer.send_verification_email(to_email, token)
    finally:
        logger.removeHandler(handler)

    # 1. Check log does NOT contain the secret token
    log_text = " ".join(r.getMessage() for r in handler.records)
    assert token not in log_text
    assert "token=[REDACTED]" in log_text

    # 2. Check file WAS written with the unredacted link and token
    files = list(tmp_path.glob("*.txt"))
    assert len(files) == 1
    content = files[0].read_text(encoding="utf-8")
    assert token in content
    assert to_email in content
    assert "Verify your email" in content


@pytest.mark.unit
def test_build_email_message_headers_and_multipart_inline_logo() -> None:
    logo_bytes = _load_logo_png()
    assert 0 < len(logo_bytes) < 10 * 1024

    html_body = "<html><body><img src='cid:aeqi-logo' alt='Aeqi' /></body></html>"
    msg = build_email_message(
        from_name="Aeqi",
        from_email="noreply@aeqi.example",
        to_email="user@example.com",
        subject="Aeqi: Verify your email address",
        plain_body="Verify your email\n\nhttps://app.aeqi.example/verify-email?token=abc",
        html_body=html_body,
        reply_to="support@aeqi.example",
    )

    assert msg["From"] == "Aeqi <noreply@aeqi.example>"
    assert msg["To"] == "user@example.com"
    assert msg["Subject"] == "Aeqi: Verify your email address"
    assert msg["Message-ID"].startswith("<") and msg["Message-ID"].endswith("@aeqi.example>")
    assert msg["Reply-To"] == "support@aeqi.example"
    assert msg.get_content_type() == "multipart/alternative"

    parts = msg.get_payload()
    assert len(parts) == 2
    assert parts[0].get_content_type() == "text/plain"
    assert parts[1].get_content_type() == "multipart/related"

    related = parts[1].get_payload()
    assert len(related) == 2
    assert related[0].get_content_type() == "text/html"
    assert related[1].get_content_type() == "image/png"
    assert related[1]["Content-ID"] == "<aeqi-logo>"
    assert "inline" in (related[1]["Content-Disposition"] or "")


@pytest.mark.unit
def test_verification_and_reset_email_content_constraints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[tuple[str, str, str, str | None]] = []

    class CapturingMailer(ConsoleFileMailer):
        def send_mail(
            self,
            to_email: str,
            subject: str,
            body: str,
            link: str,
            raw_token: str,
            html_body: str | None = None,
        ) -> None:
            captured.append((subject, body, link, html_body))

    mailer = CapturingMailer(storage_dir=tmp_path)
    mailer.send_verification_email("user@example.com", "tok_verify_123")
    mailer.send_password_reset_email("user@example.com", "tok_reset_456")

    assert len(captured) == 2
    v_subj, v_plain, v_link, v_html = captured[0]
    r_subj, r_plain, r_link, r_html = captured[1]

    assert v_subj == "Aeqi: Verify your email address"
    assert r_subj == "Aeqi: Reset your password"
    assert v_link in v_plain.splitlines()
    assert r_link in r_plain.splitlines()

    for html_doc in (v_html, r_html):
        assert html_doc is not None
        assert len(html_doc.encode("utf-8")) < 100 * 1024
        assert "cid:aeqi-logo" in html_doc
        assert "prefers-color-scheme: dark" in html_doc
        assert 'name="color-scheme"' in html_doc
        assert "Aeqi flags items for human review and is not legal advice." in html_doc
        assert "<svg" not in html_doc.lower()

    assert r_html is not None
    assert "If you didn&#x27;t ask for this, ignore this email; your password stays unchanged." in r_html
