"""Unit tests for console/file mailer and token log redaction."""

from __future__ import annotations

import datetime
import ipaddress
import logging
import socket
import ssl
import threading
from pathlib import Path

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
