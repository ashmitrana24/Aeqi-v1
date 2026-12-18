"""Unit tests for console/file mailer and token log redaction."""

from __future__ import annotations

import datetime
import ipaddress
import logging
import smtplib
import socket
import ssl
import threading
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from clauseguard.auth.mailer import (
    ConsoleFileMailer,
    SMTPMailer,
    _load_logo_png,
    _redact_token,
    build_email_message,
    validate_mail_startup,
)
from clauseguard.config import Settings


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


def _write_self_signed_cert(tmp_path: Path) -> tuple[Path, Path]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")])
    now = datetime.datetime.now(datetime.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(hours=1))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    cert_path = tmp_path / "cert.pem"
    key_path = tmp_path / "key.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    return cert_path, key_path


@pytest.mark.unit
def test_smtp_ssl_rejects_bad_certificate(tmp_path: Path) -> None:
    cert_path, key_path = _write_self_signed_cert(tmp_path)
    srv_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    srv_ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    port = sock.getsockname()[1]

    def _serve() -> None:
        try:
            conn, _ = sock.accept()
            with conn:
                try:
                    with srv_ctx.wrap_socket(conn, server_side=True) as tls_conn:
                        tls_conn.sendall(b"220 fake ESMTP\r\n")
                except ssl.SSLError:
                    pass
        finally:
            sock.close()

    t = threading.Thread(target=_serve, daemon=True)
    t.start()

    cfg = Settings(
        mail_backend="smtp",
        smtp_host="127.0.0.1",
        smtp_port=port,
        smtp_use_ssl=True,
        smtp_use_tls=False,
        smtp_from_email="noreply@aeqi.example",
    )
    mailer = SMTPMailer(cfg)
    with pytest.raises(ssl.SSLCertVerificationError):
        mailer.send_mail(
            "user@example.com",
            "Subject",
            "Body",
            "https://app.aeqi.example/verify?token=t",
            "t",
        )
    t.join(timeout=2)


@pytest.mark.unit
def test_smtp_starttls_rejects_bad_certificate(tmp_path: Path) -> None:
    cert_path, key_path = _write_self_signed_cert(tmp_path)
    srv_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    srv_ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    sock.listen(1)
    port = sock.getsockname()[1]

    def _serve() -> None:
        try:
            conn, _ = sock.accept()
            with conn:
                conn.sendall(b"220 127.0.0.1 ESMTP\r\n")
                conn.recv(1024)  # EHLO
                conn.sendall(b"250-127.0.0.1\r\n250 STARTTLS\r\n")
                conn.recv(1024)  # STARTTLS
                conn.sendall(b"220 Ready to start TLS\r\n")
                try:
                    with srv_ctx.wrap_socket(conn, server_side=True) as tls_conn:
                        tls_conn.recv(1024)
                except ssl.SSLError:
                    pass
        finally:
            sock.close()

    t = threading.Thread(target=_serve, daemon=True)
    t.start()

    cfg = Settings(
        mail_backend="smtp",
        smtp_host="127.0.0.1",
        smtp_port=port,
        smtp_use_ssl=False,
        smtp_use_tls=True,
        smtp_from_email="noreply@aeqi.example",
    )
    mailer = SMTPMailer(cfg)
    with pytest.raises(ssl.SSLCertVerificationError):
        mailer.send_mail(
            "user@example.com",
            "Subject",
            "Body",
            "https://app.aeqi.example/verify?token=t",
            "t",
        )
    t.join(timeout=2)


@pytest.mark.unit
def test_startup_validation_missing_smtp_settings() -> None:
    cfg = Settings(
        mail_backend="smtp",
        smtp_host="",
        smtp_username=None,
        smtp_password=None,
        smtp_from_email="",
    )
    with pytest.raises(RuntimeError) as exc_info:
        validate_mail_startup(cfg)
    msg = str(exc_info.value)
    assert "SMTP_HOST" in msg
    assert "SMTP_USERNAME" in msg
    assert "SMTP_PASSWORD" in msg
    assert "SMTP_FROM_EMAIL" in msg


@pytest.mark.unit
def test_startup_validation_does_not_leak_values() -> None:
    secret_pw = "super_secret_pw_999"
    cfg = Settings(
        mail_backend="smtp",
        smtp_host="smtp.example.com",
        smtp_username="user@example.com",
        smtp_password=secret_pw,
        smtp_from_email="",
    )
    with pytest.raises(RuntimeError) as exc_info:
        validate_mail_startup(cfg)
    msg = str(exc_info.value)
    assert "SMTP_FROM_EMAIL" in msg
    assert secret_pw not in msg
    assert "user@example.com" not in msg


@pytest.mark.unit
@pytest.mark.parametrize(
    "kwargs",
    [
        {"env": "production", "frontend_base_url": "http://localhost:3000"},
        {"beta_mode": True, "frontend_base_url": "http://127.0.0.1:3000"},
    ],
)
def test_startup_validation_rejects_localhost_in_shared_deployment(
    kwargs: dict[str, object],
) -> None:
    cfg = Settings(mail_backend="console", **kwargs)
    with pytest.raises(RuntimeError) as exc_info:
        validate_mail_startup(cfg)
    assert "FRONTEND_BASE_URL" in str(exc_info.value)


@pytest.mark.unit
def test_startup_validation_passes_when_properly_configured() -> None:
    cfg = Settings(
        mail_backend="smtp",
        smtp_host="smtp.example.com",
        smtp_username="mailer@example.com",
        smtp_password="app-password",
        smtp_from_email="noreply@aeqi.example",
        env="production",
        beta_mode=True,
        frontend_base_url="https://app.aeqi.example",
    )
    validate_mail_startup(cfg)


@pytest.mark.unit
def test_smtp_retries_once_on_transient_connection_error(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = Settings(
        mail_backend="smtp",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_username="u",
        smtp_password="p",
        smtp_from_email="noreply@aeqi.example",
    )
    mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
    attempts = 0

    def _flaky_deliver(msg: object) -> None:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise ConnectionRefusedError("transient connection error")

    monkeypatch.setattr(mailer, "_deliver", _flaky_deliver)
    mailer.send_mail("user@example.com", "Subj", "Body", "https://app.aeqi.example/v?token=t", "t")
    assert attempts == 2


@pytest.mark.unit
def test_smtp_retries_once_on_4xx_error(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = Settings(
        mail_backend="smtp",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_username="u",
        smtp_password="p",
        smtp_from_email="noreply@aeqi.example",
    )
    mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
    attempts = 0

    def _flaky_deliver(msg: object) -> None:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise smtplib.SMTPDataError(421, b"4.3.0 Temporary system problem")

    monkeypatch.setattr(mailer, "_deliver", _flaky_deliver)
    mailer.send_mail("user@example.com", "Subj", "Body", "https://app.aeqi.example/v?token=t", "t")
    assert attempts == 2


@pytest.mark.unit
def test_smtp_never_retries_on_auth_error(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = Settings(
        mail_backend="smtp",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_username="u",
        smtp_password="p",
        smtp_from_email="noreply@aeqi.example",
    )
    mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
    attempts = 0

    def _auth_fail(msg: object) -> None:
        nonlocal attempts
        attempts += 1
        raise smtplib.SMTPAuthenticationError(535, b"5.7.8 Authentication failed")

    monkeypatch.setattr(mailer, "_deliver", _auth_fail)
    with pytest.raises(smtplib.SMTPAuthenticationError):
        mailer.send_mail("user@example.com", "Subj", "Body", "https://app.aeqi.example/v?token=t", "t")
    assert attempts == 1


@pytest.mark.unit
def test_auth_callers_handle_mailer_failure_gracefully(monkeypatch: pytest.MonkeyPatch) -> None:
    import clauseguard.api.auth_routes as auth_routes
    from clauseguard.auth.schemas import (
        RequestPasswordResetRequest,
        ResendVerificationRequest,
        SignupRequest,
    )

    class _FailingMailer:
        def send_verification_email(self, to_email: str, raw_token: str) -> None:
            raise smtplib.SMTPConnectError(421, b"Cannot connect")

        def send_password_reset_email(self, to_email: str, raw_token: str) -> None:
            raise smtplib.SMTPConnectError(421, b"Cannot connect")

    class _FakeLimiter:
        def __init__(self, resend_retry: int | None = None) -> None:
            self.resend_retry = resend_retry

        def check_signup(self, ip: str) -> None:
            return None

        def check_resend_verification(self, email: str, ip: str) -> int | None:
            return self.resend_retry

        def check_password_reset(self, email: str, ip: str) -> None:
            return None

    fake_user = types.SimpleNamespace(
        id="00000000-0000-0000-0000-000000000001",
        email="alice@example.com",
        email_verified_at=None,
    )
    fake_request = MagicMock()
    fake_request.headers = {}
    fake_request.cookies = {}
    fake_request.client = types.SimpleNamespace(host="127.0.0.1")

    cfg = Settings(mail_backend="console", require_email_verification=True)
    monkeypatch.setattr(auth_routes, "get_mailer", lambda _cfg: _FailingMailer())
    monkeypatch.setattr(auth_routes, "RateLimiter", lambda: _FakeLimiter())

    # Mail is sent after the response, so an SMTP failure can no longer change the
    # body (that difference revealed which emails are registered). The failure is
    # logged by the background task instead.
    from fastapi import BackgroundTasks

    def _run(tasks: BackgroundTasks) -> None:
        for task in tasks.tasks:
            task.func(*task.args, **task.kwargs)

    # 1. Signup: user is committed and the generic message is returned
    db_signup = MagicMock()
    db_signup.execute.return_value.scalar_one_or_none.return_value = None
    tasks = BackgroundTasks()
    res_signup = auth_routes.signup(
        SignupRequest(email="alice@example.com", password="CorrectHorseBatteryStaple1!"),
        fake_request,
        db_signup,
        cfg,
        tasks,
    )
    assert res_signup.status_code == 200
    assert db_signup.commit.called
    assert auth_routes.GENERIC_EMAIL_DISPATCH_MESSAGE.encode() in res_signup.body
    _run(tasks)  # must not raise

    # 2. Resend verification: same generic message even though the mailer fails
    db_resend = MagicMock()
    db_resend.execute.return_value.scalar_one_or_none.return_value = fake_user
    tasks = BackgroundTasks()
    res_resend = auth_routes.resend_verification(
        fake_request, db_resend, cfg, tasks, ResendVerificationRequest(email="alice@example.com")
    )
    assert res_resend.status_code == 200
    assert b"Verification email sent if eligible." in res_resend.body
    _run(tasks)

    # 3. Resend verification: rate limit still applies
    monkeypatch.setattr(auth_routes, "RateLimiter", lambda: _FakeLimiter(resend_retry=42))
    res_limited = auth_routes.resend_verification(
        fake_request, db_resend, cfg, BackgroundTasks(), ResendVerificationRequest(email="alice@example.com")
    )
    assert res_limited.status_code == 429
    assert res_limited.headers.get("Retry-After") == "42"

    # 4. Forgot password: generic message even though the mailer fails
    monkeypatch.setattr(auth_routes, "RateLimiter", lambda: _FakeLimiter())
    db_reset = MagicMock()
    db_reset.execute.return_value.scalar_one_or_none.return_value = fake_user
    tasks = BackgroundTasks()
    res_reset = auth_routes.request_password_reset(
        RequestPasswordResetRequest(email="alice@example.com"), fake_request, db_reset, cfg, tasks
    )
    assert res_reset.status_code == 200
    assert auth_routes.GENERIC_EMAIL_DISPATCH_MESSAGE.encode() in res_reset.body
    _run(tasks)


@pytest.mark.unit
def test_smtp_logging_privacy(caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch) -> None:
    secret_pw = "smtp_secret_pw_4242"
    secret_token = "raw_secret_token_998877"
    recipient = "sensitive.person@example.org"
    link = f"https://app.aeqi.example/verify-email?token={secret_token}"

    cfg = Settings(
        mail_backend="smtp",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_username="mailer@example.com",
        smtp_password=secret_pw,
        smtp_from_email="noreply@aeqi.example",
    )
    mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
    monkeypatch.setattr(mailer, "_deliver", lambda _msg: None)

    with caplog.at_level(logging.DEBUG):
        mailer.send_mail(
            recipient,
            "Aeqi: Verify your email address",
            "Verify body",
            link,
            secret_token,
        )

    log_output = caplog.text
    assert secret_token not in log_output
    assert secret_pw not in log_output
    assert recipient not in log_output
    assert "sensitive.person" not in log_output
    assert "https://" not in log_output
    assert "@example.org" in log_output

    caplog.clear()

    def _fail(_msg: object) -> None:
        raise smtplib.SMTPAuthenticationError(535, f"Auth failed for {recipient} {secret_pw}".encode())

    monkeypatch.setattr(mailer, "_deliver", _fail)
    with caplog.at_level(logging.DEBUG), pytest.raises(smtplib.SMTPAuthenticationError):
        mailer.send_mail(
            recipient,
            "Aeqi: Verify your email address",
            "Verify body",
            link,
            secret_token,
        )

    err_log = caplog.text
    assert secret_token not in err_log
    assert secret_pw not in err_log
    assert recipient not in err_log
    assert "sensitive.person" not in err_log
    assert "https://" not in err_log
    assert "@example.org" in err_log
