"""Mail interface with console/file backend for development and SMTP backend for production."""

from __future__ import annotations

import abc
import email.message
import logging
import re
import smtplib
import time
from pathlib import Path

from clauseguard.config import Settings, get_settings

logger = logging.getLogger("clauseguard.auth.mailer")


def _redact_token(text: str) -> str:
    """Redact raw tokens from log messages."""
    return re.sub(r"token=[a-zA-Z0-9_\-]+", "token=[REDACTED]", text)


class BaseMailer(abc.ABC):
    """Abstract mail delivery interface."""

    @abc.abstractmethod
    def send_mail(
        self,
        to_email: str,
        subject: str,
        body: str,
        link: str,
        raw_token: str,
    ) -> None:
        """Send an email."""

    def send_verification_email(self, to_email: str, raw_token: str) -> None:
        cfg = get_settings()
        base = cfg.frontend_base_url.rstrip("/")
        link = f"{base}/verify-email?token={raw_token}"
        subject = "ClauseGuard: Verify your email address"
        body = (
            f"Welcome to ClauseGuard!\n\n"
            f"Please verify your email address by visiting the link below:\n"
            f"{link}\n\n"
            f"This link will expire in 24 hours.\n"
            f"If you did not register for ClauseGuard, please ignore this email."
        )
        self.send_mail(to_email, subject, body, link, raw_token)

    def send_password_reset_email(self, to_email: str, raw_token: str) -> None:
        cfg = get_settings()
        base = cfg.frontend_base_url.rstrip("/")
        link = f"{base}/reset-password?token={raw_token}"
        subject = "ClauseGuard: Reset your password"
        body = (
            f"Hello,\n\n"
            f"We received a request to reset your ClauseGuard password.\n"
            f"Click the link below to set a new password:\n"
            f"{link}\n\n"
            f"This link will expire in 1 hour.\n"
            f"If you did not request a password reset, you can safely ignore this email."
        )
        self.send_mail(to_email, subject, body, link, raw_token)


class ConsoleFileMailer(BaseMailer):
    """Writes outgoing messages to a local storage directory and logs with tokens redacted."""

    def __init__(self, storage_dir: str | Path | None = None) -> None:
        cfg = get_settings()
        self.storage_dir = Path(storage_dir or cfg.mail_storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def send_mail(
        self,
        to_email: str,
        subject: str,
        body: str,
        link: str,
        raw_token: str,
    ) -> None:
        timestamp = int(time.time() * 1000)
        safe_email = re.sub(r"[^a-zA-Z0-9_\.-]", "_", to_email)
        mail_file = self.storage_dir / f"{timestamp}_{safe_email}.txt"

        content = (
            f"To: {to_email}\n"
            f"Subject: {subject}\n"
            f"Link: {link}\n"
            f"Token: {raw_token}\n\n"
            f"{body}\n"
        )
        mail_file.write_text(content, encoding="utf-8")

        redacted_link = _redact_token(link)
        logger.info(
            "Mail sent (Console/File): To=%s Subject=%r Link=%s SavedTo=%s",
            to_email,
            subject,
            redacted_link,
            mail_file,
        )


class SMTPMailer(BaseMailer):
    """Delivers mail via an SMTP server."""

    def __init__(self, cfg: Settings | None = None) -> None:
        self.cfg = cfg or get_settings()

    def send_mail(
        self,
        to_email: str,
        subject: str,
        body: str,
        link: str,
        raw_token: str,
    ) -> None:
        msg = email.message.EmailMessage()
        msg["From"] = self.cfg.smtp_from_email
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)

        try:
            with smtplib.SMTP(self.cfg.smtp_host, self.cfg.smtp_port, timeout=10) as server:
                if self.cfg.smtp_use_tls:
                    server.starttls()
                if self.cfg.smtp_username and self.cfg.smtp_password:
                    server.login(self.cfg.smtp_username, self.cfg.smtp_password)
                server.send_message(msg)

            redacted_link = _redact_token(link)
            logger.info("Mail sent (SMTP): To=%s Subject=%r Link=%s", to_email, subject, redacted_link)
        except Exception as exc:
            logger.error("Failed to send email via SMTP to %s: %s", to_email, exc)
            raise


def get_mailer(cfg: Settings | None = None) -> BaseMailer:
    """Return appropriate mailer instance based on configuration."""
    if cfg is None:
        cfg = get_settings()
    if cfg.mail_backend.lower() == "smtp":
        return SMTPMailer(cfg)
    return ConsoleFileMailer(cfg.mail_storage_dir)
