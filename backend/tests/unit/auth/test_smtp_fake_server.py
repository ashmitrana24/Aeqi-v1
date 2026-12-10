"""Unit tests for SMTPMailer and send_test CLI against a local fake SMTP server."""

from __future__ import annotations

import email
import email.policy
import logging
import smtplib
import socket
import ssl
import threading
from pathlib import Path

import pytest

from clauseguard.auth.mailer import SMTPMailer
from clauseguard.config import Settings
from clauseguard.mail import send_test
from tests.unit.auth.test_mailer import _write_self_signed_cert


class _FakeSMTPServer:
    """Minimal local TCP/TLS SMTP server for unit testing (no real sends)."""

    def __init__(
        self,
        *,
        use_ssl: bool = False,
        support_starttls: bool = False,
        ssl_context: ssl.SSLContext | None = None,
        fail_first_with_421: bool = False,
        fail_auth_535: bool = False,
    ) -> None:
        self.use_ssl = use_ssl
        self.support_starttls = support_starttls
        self.ssl_context = ssl_context
        self.fail_first_with_421 = fail_first_with_421
        self.fail_auth_535 = fail_auth_535

        self.connections = 0
        self.saw_starttls = False
        self.received_raw_messages: list[bytes] = []

        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(5)
        self._sock.settimeout(0.5)
        self.port: int = self._sock.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def __enter__(self) -> _FakeSMTPServer:
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._stop.set()
        self._sock.close()
        self._thread.join(timeout=2)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except TimeoutError:
                continue
            except OSError:
                break
            self.connections += 1
            self._handle_client(conn, self.connections)

    def _handle_client(self, raw_conn: socket.socket, conn_num: int) -> None:
        conn: socket.socket = raw_conn
        try:
            if self.use_ssl and self.ssl_context is not None:
                conn = self.ssl_context.wrap_socket(raw_conn, server_side=True)

            if self.fail_first_with_421 and conn_num == 1:
                conn.sendall(b"421 4.3.0 Temporary local error\r\n")
                return

            conn.sendall(b"220 127.0.0.1 ESMTP FakeSMTP\r\n")
            buf = b""
            in_data = False
            data_chunks: list[bytes] = []

            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buf += chunk

                if in_data:
                    if b"\r\n.\r\n" in buf:
                        body_part, buf = buf.split(b"\r\n.\r\n", 1)
                        data_chunks.append(body_part)
                        self.received_raw_messages.append(b"".join(data_chunks))
                        data_chunks.clear()
                        in_data = False
                        conn.sendall(b"250 2.0.0 OK\r\n")
                    else:
                        data_chunks.append(buf)
                        buf = b""
                    continue

                while b"\r\n" in buf:
                    line, buf = buf.split(b"\r\n", 1)
                    upper = line.upper()
                    if upper.startswith(b"EHLO") or upper.startswith(b"HELO"):
                        caps = [b"250-127.0.0.1", b"250-AUTH PLAIN LOGIN"]
                        if self.support_starttls and not self.saw_starttls:
                            caps.append(b"250-STARTTLS")
                        caps.append(b"250 OK")
                        conn.sendall(b"\r\n".join(caps) + b"\r\n")
                    elif upper.startswith(b"STARTTLS") and self.ssl_context is not None:
                        self.saw_starttls = True
                        conn.sendall(b"220 Ready to start TLS\r\n")
                        conn = self.ssl_context.wrap_socket(conn, server_side=True)
                    elif upper.startswith(b"AUTH"):
                        if self.fail_auth_535:
                            conn.sendall(b"535 5.7.8 Authentication credentials invalid\r\n")
                        else:
                            conn.sendall(b"235 2.7.0 Authentication successful\r\n")
                    elif upper.startswith(b"MAIL FROM") or upper.startswith(b"RCPT TO"):
                        conn.sendall(b"250 2.1.0 OK\r\n")
                    elif upper == b"DATA":
                        in_data = True
                        conn.sendall(b"354 End data with <CR><LF>.<CR><LF>\r\n")
                        if buf:
                            if b"\r\n.\r\n" in buf:
                                body_part, buf = buf.split(b"\r\n.\r\n", 1)
                                self.received_raw_messages.append(body_part)
                                in_data = False
                                conn.sendall(b"250 2.0.0 OK\r\n")
                            else:
                                data_chunks.append(buf)
                                buf = b""
                    elif upper == b"QUIT":
                        conn.sendall(b"221 2.0.0 Bye\r\n")
                        return
                    else:
                        conn.sendall(b"250 OK\r\n")
        finally:
            conn.close()


def _make_server_and_client_ctx(tmp_path: Path) -> tuple[ssl.SSLContext, ssl.SSLContext]:
    cert_path, key_path = _write_self_signed_cert(tmp_path)
    srv_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    srv_ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
    cli_ctx = ssl.create_default_context(cafile=str(cert_path))
    return srv_ctx, cli_ctx


@pytest.mark.unit
def test_fake_smtp_headers_multipart_and_starttls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    srv_ctx, cli_ctx = _make_server_and_client_ctx(tmp_path)
    monkeypatch.setattr(ssl, "create_default_context", lambda: cli_ctx)

    with _FakeSMTPServer(support_starttls=True, ssl_context=srv_ctx) as srv:
        cfg = Settings(
            mail_backend="smtp",
            smtp_host="127.0.0.1",
            smtp_port=srv.port,
            smtp_username="mailer@aeqi.example",
            smtp_password="test-app-password",
            smtp_use_tls=True,
            smtp_use_ssl=False,
            smtp_from_name="Aeqi",
            smtp_from_email="noreply@aeqi.example",
            smtp_reply_to="support@aeqi.example",
        )
        mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
        mailer.send_verification_email("alice@example.com", "tok_fake_123")

        assert srv.saw_starttls is True
        assert len(srv.received_raw_messages) == 1

    parsed = email.message_from_bytes(srv.received_raw_messages[0], policy=email.policy.default)
    assert parsed["From"] == "Aeqi <noreply@aeqi.example>"
    assert parsed["Reply-To"] == "support@aeqi.example"
    assert parsed["Subject"] == "Aeqi: Verify your email address"
    assert parsed["Message-ID"] is not None
    assert parsed.get_content_type() == "multipart/alternative"

    parts = parsed.get_payload()
    assert parts[0].get_content_type() == "text/plain"
    assert parts[1].get_content_type() == "multipart/related"
    related = parts[1].get_payload()
    assert related[0].get_content_type() == "text/html"
    assert related[1].get_content_type() == "image/png"
    assert related[1]["Content-ID"] == "<aeqi-logo>"


@pytest.mark.unit
def test_fake_smtp_ssl_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    srv_ctx, cli_ctx = _make_server_and_client_ctx(tmp_path)
    monkeypatch.setattr(ssl, "create_default_context", lambda: cli_ctx)

    with _FakeSMTPServer(use_ssl=True, ssl_context=srv_ctx) as srv:
        cfg = Settings(
            mail_backend="smtp",
            smtp_host="127.0.0.1",
            smtp_port=srv.port,
            smtp_username="mailer@aeqi.example",
            smtp_password="test-app-password",
            smtp_use_tls=False,
            smtp_use_ssl=True,
            smtp_from_email="noreply@aeqi.example",
        )
        mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
        mailer.send_password_reset_email("bob@example.com", "tok_reset_456")

        assert len(srv.received_raw_messages) == 1


@pytest.mark.unit
def test_fake_smtp_retries_transient_421_and_succeeds() -> None:
    with _FakeSMTPServer(fail_first_with_421=True) as srv:
        cfg = Settings(
            mail_backend="smtp",
            smtp_host="127.0.0.1",
            smtp_port=srv.port,
            smtp_username="mailer@aeqi.example",
            smtp_password="test-app-password",
            smtp_use_tls=False,
            smtp_use_ssl=False,
            smtp_from_email="noreply@aeqi.example",
        )
        mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
        mailer.send_mail("user@example.com", "Subj", "Body", "https://app.aeqi.example/v?token=t", "t")
        assert srv.connections == 2
        assert len(srv.received_raw_messages) == 1


@pytest.mark.unit
def test_fake_smtp_no_retry_on_535_auth_failure() -> None:
    with _FakeSMTPServer(fail_auth_535=True) as srv:
        cfg = Settings(
            mail_backend="smtp",
            smtp_host="127.0.0.1",
            smtp_port=srv.port,
            smtp_username="mailer@aeqi.example",
            smtp_password="wrong-password",
            smtp_use_tls=False,
            smtp_use_ssl=False,
            smtp_from_email="noreply@aeqi.example",
        )
        mailer = SMTPMailer(cfg, retry_delay_seconds=0.0)
        with pytest.raises(smtplib.SMTPAuthenticationError):
            mailer.send_mail("user@example.com", "Subj", "Body", "https://app.aeqi.example/v?token=t", "t")
        assert srv.connections == 1


@pytest.mark.unit
def test_send_test_cli_prints_sent_ok_and_error_type(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    with _FakeSMTPServer() as srv:
        cfg = Settings(
            mail_backend="smtp",
            smtp_host="127.0.0.1",
            smtp_port=srv.port,
            smtp_username="mailer@aeqi.example",
            smtp_password="secret_cli_password",
            smtp_use_tls=False,
            smtp_use_ssl=False,
            smtp_from_email="noreply@aeqi.example",
            frontend_base_url="https://app.aeqi.example",
        )
        monkeypatch.setattr(send_test, "get_settings", lambda: cfg)
        with caplog.at_level(logging.INFO):
            rc = send_test.main(["--to", "qa@example.com"])
        out = capsys.readouterr().out.strip()
        assert rc == 0
        assert out == "SENT OK"
        assert "secret_cli_password" not in caplog.text
        assert "qa@example.com" not in caplog.text

    with _FakeSMTPServer(fail_auth_535=True) as srv:
        cfg_fail = Settings(
            mail_backend="smtp",
            smtp_host="127.0.0.1",
            smtp_port=srv.port,
            smtp_username="mailer@aeqi.example",
            smtp_password="secret_cli_password",
            smtp_use_tls=False,
            smtp_use_ssl=False,
            smtp_from_email="noreply@aeqi.example",
            frontend_base_url="https://app.aeqi.example",
        )
        monkeypatch.setattr(send_test, "get_settings", lambda: cfg_fail)
        rc_fail = send_test.main(["--to", "qa@example.com"])
        out_fail = capsys.readouterr().out.strip()
        assert rc_fail == 1
        assert out_fail == "SMTPAuthenticationError"
        assert "secret_cli_password" not in out_fail
