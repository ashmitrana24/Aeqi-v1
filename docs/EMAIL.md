# Aeqi Email Delivery Guide

This guide explains how to configure outgoing verification and password-reset emails for Aeqi.

## Environment Variables

Configure these environment variable names in your `.env` file (names only; keep all values secret):

- `MAIL_BACKEND` — set to `console` for local file output or `smtp` for live delivery
- `MAIL_STORAGE_DIR` — directory for saved messages when `MAIL_BACKEND` is `console`
- `SMTP_HOST` — SMTP server hostname
- `SMTP_PORT` — SMTP port (`587` for STARTTLS, `465` for implicit SSL)
- `SMTP_USERNAME` — SMTP login username
- `SMTP_PASSWORD` — SMTP login password or app password
- `SMTP_USE_TLS` — enable STARTTLS certificate verification
- `SMTP_USE_SSL` — enable implicit TLS (`SMTP_SSL`) for port `465`
- `SMTP_FROM_EMAIL` — sender email address
- `SMTP_FROM_NAME` — sender display name (defaults to `Aeqi`)
- `SMTP_REPLY_TO` — optional Reply-To address
- `FRONTEND_BASE_URL` — public base URL used to build verification and reset links
- `APP_ENV` / `BETA_MODE` — deployment mode flags; startup validation rejects a `localhost` `FRONTEND_BASE_URL` in shared deployments

## Generic Gmail App-Password Setup

To send through a standard Gmail account during early testing:

1. Enable 2-Step Verification on the Google Account.
2. Open your Google Account security settings and create an App Password for Mail.
3. Set `MAIL_BACKEND` to `smtp`, `SMTP_HOST` to Gmail's SMTP server, and choose either STARTTLS on port `587` (`SMTP_USE_TLS`) or implicit SSL on port `465` (`SMTP_USE_SSL`).
4. Set `SMTP_USERNAME` and `SMTP_FROM_EMAIL` to your Gmail address, and set `SMTP_PASSWORD` to the generated App Password.
5. Verify delivery from the backend directory with:

```bash
python -m clauseguard.mail.send_test --to <recipient-address>
```

## Using `FRONTEND_BASE_URL` with a Tunnel

Every verification and password-reset link in Aeqi emails is built from `FRONTEND_BASE_URL`. When sharing a local instance over a tunnel (such as Cloudflare Tunnel, ngrok, or a reverse proxy), set `FRONTEND_BASE_URL` to the public tunnel URL rather than `localhost`. Otherwise, recipients clicking the link on another device will be sent to their own machine's `localhost` and fail to reach Aeqi. Startup validation enforces this whenever `APP_ENV` or `BETA_MODE` indicates a shared deployment.

## Spam Folder and "Report not spam"

Early-stage mail sent from a personal or test account may land in a recipient's Spam or Promotions folder. Ask beta testers to check their Spam folder if an email does not arrive within a minute, and click **Report not spam** (or move the message to Inbox) so their mail provider learns to trust future Aeqi messages.

## End-to-End Test Override

Playwright end-to-end tests read verification and password-reset tokens from console mail files and must never send real email. The suite refuses to run unless the `api` reports the `console` mail backend, including when the backend cannot be determined. Start the `api` service with the E2E override before running Playwright:

```bash
docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --force-recreate api
```

When finished, switch back to the normal configuration:

```bash
docker compose up -d --force-recreate api
```

## Moving to a Custom Domain Later

For production reliability and inbox placement, plan to move from a personal account to a dedicated transactional email provider on a custom domain (for example, `noreply@<your-domain>`). Configure DNS records for:

- **SPF** — authorizes your mail provider's servers to send for your domain.
- **DKIM** — cryptographically signs outgoing Aeqi messages so recipients can verify authenticity.
- **DMARC** — specifies how receivers should handle messages that fail SPF or DKIM checks.
