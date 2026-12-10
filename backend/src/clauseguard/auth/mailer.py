"""Mail interface with console/file backend for development and SMTP backend for production."""

from __future__ import annotations

import abc
import email.message
import email.utils
import hashlib
import html
import logging
import re
import smtplib
import ssl
import time
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from clauseguard.config import Settings, get_settings

logger = logging.getLogger("clauseguard.auth.mailer")

_ASSETS_DIR = Path(__file__).resolve().parent / "assets"
_LOGO_PNG_PATH = _ASSETS_DIR / "aeqi-logo.png"
_LOGO_CID = "aeqi-logo"

_FOOTER_TEXT = (
    "You received this because this address was used to sign up for Aeqi. "
    "Aeqi flags items for human review and is not legal advice."
)


@lru_cache(maxsize=1)
def _load_logo_png() -> bytes:
    """Load the embedded Aeqi PNG logo bytes from package assets."""
    return _LOGO_PNG_PATH.read_bytes()


def _redact_token(text: str) -> str:
    """Redact raw tokens from log messages."""
    return re.sub(r"token=[a-zA-Z0-9_\-]+", "token=[REDACTED]", text)


def _mask_recipient(email_addr: str) -> str:
    """Return only a short hash and domain for privacy-safe logging."""
    normalized = email_addr.strip().lower()
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:8]
    domain = normalized.split("@", 1)[1] if "@" in normalized else "unknown"
    return f"<{digest}@{domain}>"


def _build_email_html(
    *,
    preheader: str,
    title: str,
    intro_sentence_1: str,
    intro_sentence_2: str,
    cta_label: str,
    link: str,
    expiry_line: str,
    security_line: str,
) -> str:
    """Render a table-based, inline-CSS HTML email using Aeqi style-guide tokens."""
    esc_preheader = html.escape(preheader)
    esc_title = html.escape(title)
    esc_s1 = html.escape(intro_sentence_1)
    esc_s2 = html.escape(intro_sentence_2)
    esc_cta = html.escape(cta_label)
    esc_link = html.escape(link, quote=True)
    esc_expiry = html.escape(expiry_line)
    esc_security = html.escape(security_line)
    esc_footer = html.escape(_FOOTER_TEXT)

    font_sans = (
        "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
        "Helvetica, Arial, sans-serif"
    )
    font_mono = (
        "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, "
        "Consolas, monospace"
    )

    return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="color-scheme" content="light dark" />
  <meta name="supported-color-schemes" content="light dark" />
  <title>{esc_title}</title>
  <style>
    :root {{
      color-scheme: light dark;
      supported-color-schemes: light dark;
    }}
    @media (prefers-color-scheme: dark) {{
      body, .email-bg {{
        background-color: #09090b !important;
      }}
      .email-card {{
        background-color: #121215 !important;
        border-color: #27272a !important;
      }}
      .email-wordmark {{
        color: #fafafa !important;
      }}
      .email-text-primary {{
        color: #fafafa !important;
      }}
      .email-text-secondary {{
        color: #a1a1aa !important;
      }}
      .email-text-muted {{
        color: #71717a !important;
      }}
      .email-border {{
        border-color: #27272a !important;
      }}
      .email-link {{
        color: #b0cff6 !important;
      }}
      .email-btn-td {{
        background-color: #4f46e5 !important;
        border-color: #4338ca !important;
      }}
      .email-btn-a {{
        color: #ffffff !important;
      }}
    }}
  </style>
</head>
<body class="email-bg" style="margin:0;padding:0;background-color:#fcfcfd;font-family:{font_sans};-webkit-font-smoothing:antialiased;">
  <div style="display:none;font-size:1px;color:#fcfcfd;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
    {esc_preheader}&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;
  </div>
  <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" class="email-bg" style="background-color:#fcfcfd;">
    <tr>
      <td align="center" style="padding:32px 16px;">
        <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width:600px;">
          <tr>
            <td class="email-card" style="background-color:#ffffff;border:1px solid #e2e8f0;border-radius:12px;padding:32px 28px;">
              <!-- Logo Header -->
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%">
                <tr>
                  <td style="padding-bottom:24px;">
                    <table role="presentation" cellpadding="0" cellspacing="0" border="0">
                      <tr>
                        <td valign="middle" style="background-color:#fafaf9;border:1px solid #e7e5e4;border-radius:8px;padding:6px 8px;">
                          <img src="cid:{_LOGO_CID}" alt="Aeqi" width="32" height="27" style="display:block;border:0;outline:none;text-decoration:none;font-family:{font_sans};font-size:14px;font-weight:700;color:#1c1917;" />
                        </td>
                        <td valign="middle" class="email-wordmark" style="padding-left:10px;font-family:{font_sans};font-size:20px;font-weight:700;letter-spacing:-0.03em;color:#1c1917;">
                          Aeqi
                        </td>
                      </tr>
                    </table>
                  </td>
                </tr>
              </table>

              <!-- Title -->
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%">
                <tr>
                  <td class="email-text-primary" style="padding-bottom:12px;font-family:{font_sans};font-size:24px;font-weight:600;line-height:1.25;letter-spacing:-0.02em;color:#0f172a;">
                    {esc_title}
                  </td>
                </tr>
                <!-- Two friendly sentences -->
                <tr>
                  <td class="email-text-secondary" style="padding-bottom:24px;font-family:{font_sans};font-size:15px;font-weight:400;line-height:1.625;color:#475569;">
                    {esc_s1} {esc_s2}
                  </td>
                </tr>
              </table>

              <!-- Prominent Outlook-safe Button (min 44px height) -->
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="padding-bottom:24px;">
                <tr>
                  <td align="center" bgcolor="#1c1917" class="email-btn-td" style="background-color:#1c1917;border-top:1px solid #0c0a09;border-left:1px solid #0c0a09;border-right:1px solid #0c0a09;border-bottom:2px solid #0c0a09;border-radius:6px;">
                    <a href="{esc_link}" target="_blank" class="email-btn-a" style="display:inline-block;padding:13px 24px;min-height:44px;box-sizing:border-box;font-family:{font_mono};font-size:13px;font-weight:500;line-height:18px;letter-spacing:0.84px;text-transform:uppercase;color:#fafaf9;text-decoration:none;border-radius:6px;">
                      {esc_cta}
                    </a>
                  </td>
                </tr>
              </table>

              <!-- Plain Link Fallback -->
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%">
                <tr>
                  <td class="email-text-secondary" style="padding-bottom:6px;font-family:{font_sans};font-size:14px;line-height:1.5;color:#475569;">
                    If the button doesn&rsquo;t work, copy and paste this link into your browser:
                  </td>
                </tr>
                <tr>
                  <td style="padding-bottom:20px;font-family:{font_mono};font-size:14px;line-height:1.5;word-break:break-all;">
                    <a href="{esc_link}" target="_blank" class="email-link" style="color:#1252a1;text-decoration:underline;">{esc_link}</a>
                  </td>
                </tr>
                <!-- Expiry & Security -->
                <tr>
                  <td class="email-text-secondary" style="padding-bottom:8px;font-family:{font_sans};font-size:14px;line-height:1.5;color:#475569;">
                    {esc_expiry}
                  </td>
                </tr>
                <tr>
                  <td class="email-text-secondary" style="padding-bottom:24px;font-family:{font_sans};font-size:14px;line-height:1.5;color:#475569;">
                    {esc_security}
                  </td>
                </tr>
              </table>

              <!-- Quiet Footer -->
              <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%">
                <tr>
                  <td class="email-border email-text-muted" style="border-top:1px solid #e2e8f0;padding-top:16px;font-family:{font_sans};font-size:12px;line-height:1.5;color:#64748b;">
                    {esc_footer}
                  </td>
                </tr>
              </table>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""


def build_email_message(
    *,
    from_name: str,
    from_email: str,
    to_email: str,
    subject: str,
    plain_body: str,
    html_body: str,
    reply_to: str | None = None,
) -> email.message.EmailMessage:
    """Build a multipart/alternative EmailMessage with inline PNG logo."""
    msg = email.message.EmailMessage()
    msg["From"] = email.utils.formataddr((from_name, from_email))
    msg["To"] = to_email
    msg["Subject"] = subject

    domain = from_email.split("@", 1)[1] if "@" in from_email else "aeqi.local"
    msg["Message-ID"] = email.utils.make_msgid(domain=domain)
    if reply_to and reply_to.strip():
        msg["Reply-To"] = reply_to.strip()

    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")
    html_part = msg.get_payload()[1]
    html_part.add_related(
        _load_logo_png(),
        maintype="image",
        subtype="png",
        cid=f"<{_LOGO_CID}>",
        filename="aeqi-logo.png",
        disposition="inline",
    )
    return msg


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
        html_body: str | None = None,
    ) -> None:
        """Send an email."""

    def send_verification_email(self, to_email: str, raw_token: str) -> None:
        cfg = get_settings()
        base = cfg.frontend_base_url.rstrip("/")
        link = f"{base}/verify-email?token={raw_token}"
        subject = "Aeqi: Verify your email address"
        title = "Verify your email"
        s1 = "Thanks for signing up for Aeqi."
        s2 = "Click the button below to verify your email address and activate your account."
        expiry = "This link expires in 24 hours."
        security = "If you didn't sign up for Aeqi, you can safely ignore this email."

        plain_body = (
            f"{title}\n\n"
            f"{s1} {s2}\n\n"
            f"{link}\n\n"
            f"{expiry}\n"
            f"{security}\n\n"
            f"--\n{_FOOTER_TEXT}"
        )
        html_body = _build_email_html(
            preheader="Confirm your email address to activate your Aeqi account and start reviewing documents.",
            title=title,
            intro_sentence_1=s1,
            intro_sentence_2=s2,
            cta_label="Verify email",
            link=link,
            expiry_line=expiry,
            security_line=security,
        )
        self.send_mail(to_email, subject, plain_body, link, raw_token, html_body=html_body)

    def send_password_reset_email(self, to_email: str, raw_token: str) -> None:
        cfg = get_settings()
        base = cfg.frontend_base_url.rstrip("/")
        link = f"{base}/reset-password?token={raw_token}"
        subject = "Aeqi: Reset your password"
        title = "Reset your password"
        s1 = "We received a request to reset the password for your Aeqi account."
        s2 = "Click the button below to choose a new password."
        expiry = "This link expires in 1 hour."
        security = "If you didn't ask for this, ignore this email; your password stays unchanged."

        plain_body = (
            f"{title}\n\n"
            f"{s1} {s2}\n\n"
            f"{link}\n\n"
            f"{expiry}\n"
            f"{security}\n\n"
            f"--\n{_FOOTER_TEXT}"
        )
        html_body = _build_email_html(
            preheader="Reset your Aeqi account password using the secure link inside. Expires in one hour.",
            title=title,
            intro_sentence_1=s1,
            intro_sentence_2=s2,
            cta_label="Reset password",
            link=link,
            expiry_line=expiry,
            security_line=security,
        )
        self.send_mail(to_email, subject, plain_body, link, raw_token, html_body=html_body)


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
        html_body: str | None = None,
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

    def __init__(
        self,
        cfg: Settings | None = None,
        retry_delay_seconds: float = 0.5,
    ) -> None:
        self.cfg = cfg or get_settings()
        self.retry_delay_seconds = retry_delay_seconds

    @staticmethod
    def _is_transient_error(exc: Exception) -> bool:
        if isinstance(exc, (smtplib.SMTPAuthenticationError, ssl.SSLError)):
            return False
        if isinstance(exc, (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected)):
            return True
        if isinstance(exc, smtplib.SMTPResponseException):
            return 400 <= exc.smtp_code < 500
        if isinstance(exc, smtplib.SMTPRecipientsRefused):
            return any(400 <= code < 500 for code, _ in exc.recipients.values())
        if isinstance(exc, OSError):
            return True
        return False

    def _deliver(self, msg: email.message.EmailMessage) -> None:
        context = ssl.create_default_context()
        if self.cfg.smtp_use_ssl:
            with smtplib.SMTP_SSL(
                self.cfg.smtp_host,
                self.cfg.smtp_port,
                timeout=10,
                context=context,
            ) as server:
                self._authenticate_and_send(server, msg)
        else:
            with smtplib.SMTP(self.cfg.smtp_host, self.cfg.smtp_port, timeout=10) as server:
                if self.cfg.smtp_use_tls:
                    server.starttls(context=context)
                self._authenticate_and_send(server, msg)

    def _authenticate_and_send(
        self,
        server: smtplib.SMTP,
        msg: email.message.EmailMessage,
    ) -> None:
        if self.cfg.smtp_username and self.cfg.smtp_password:
            server.login(self.cfg.smtp_username, self.cfg.smtp_password)
        server.send_message(msg)

    def send_mail(
        self,
        to_email: str,
        subject: str,
        body: str,
        link: str,
        raw_token: str,
        html_body: str | None = None,
    ) -> None:
        rendered_html = html_body or _build_email_html(
            preheader=subject,
            title=subject,
            intro_sentence_1=body,
            intro_sentence_2="",
            cta_label="Open link",
            link=link,
            expiry_line="",
            security_line="",
        )
        msg = build_email_message(
            from_name=self.cfg.smtp_from_name,
            from_email=self.cfg.smtp_from_email,
            to_email=to_email,
            subject=subject,
            plain_body=body,
            html_body=rendered_html,
            reply_to=self.cfg.smtp_reply_to,
        )

        try:
            try:
                self._deliver(msg)
            except Exception as exc:
                if not self._is_transient_error(exc):
                    raise
                if self.retry_delay_seconds > 0:
                    time.sleep(self.retry_delay_seconds)
                self._deliver(msg)

            logger.info(
                "Mail sent (SMTP): Recipient=%s Subject=%r",
                _mask_recipient(to_email),
                subject,
            )
        except Exception as exc:
            logger.error(
                "Failed to send email via SMTP to %s: %s",
                _mask_recipient(to_email),
                type(exc).__name__,
            )
            raise


def validate_mail_startup(cfg: Settings) -> None:
    """Validate mail and frontend URL configuration at application startup."""
    if cfg.mail_backend.strip().lower() == "smtp":
        missing: list[str] = []
        if not cfg.smtp_host or not cfg.smtp_host.strip():
            missing.append("SMTP_HOST")
        if not cfg.smtp_username or not cfg.smtp_username.strip():
            missing.append("SMTP_USERNAME")
        if not cfg.smtp_password or not cfg.smtp_password.strip():
            missing.append("SMTP_PASSWORD")
        if not cfg.smtp_from_email or not cfg.smtp_from_email.strip():
            missing.append("SMTP_FROM_EMAIL")
        if missing:
            raise RuntimeError(
                "CRITICAL CONFIGURATION ERROR: MAIL_BACKEND=smtp requires "
                f"{', '.join(missing)} to be set."
            )

    if cfg.is_shared_deployment:
        parsed = urlparse(cfg.frontend_base_url)
        host = (parsed.hostname or "").lower()
        if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
            raise RuntimeError(
                "CRITICAL CONFIGURATION ERROR: FRONTEND_BASE_URL must not point to "
                "localhost when APP_ENV or BETA_MODE indicates a shared deployment."
            )


def get_mailer(cfg: Settings | None = None) -> BaseMailer:
    """Return appropriate mailer instance based on configuration."""
    if cfg is None:
        cfg = get_settings()
    if cfg.mail_backend.lower() == "smtp":
        return SMTPMailer(cfg)
    return ConsoleFileMailer(cfg.mail_storage_dir)
