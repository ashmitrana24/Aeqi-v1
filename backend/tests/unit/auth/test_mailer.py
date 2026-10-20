"""Unit tests for console/file mailer and token log redaction."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from clauseguard.auth.mailer import ConsoleFileMailer, _redact_token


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
