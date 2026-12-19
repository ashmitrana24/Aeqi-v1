# Aeqi Beta: Running and Testing

## Start and stop

Requirements: Docker Desktop, a filled-in `.env` (real SMTP), and `cloudflared`
(`winget install --id Cloudflare.cloudflared`).

```powershell
scripts\beta_start.ps1   # tunnel + stack; prints the public https URL
scripts\beta_stop.ps1    # stops the tunnel and containers; data is kept
```

`beta_start.ps1` opens a Cloudflare quick tunnel to the web app, then starts the
stack with `docker-compose.beta.yml`, which sets:

| Setting | Value | Why |
|---|---|---|
| `PUBLIC_BASE_URL` | the tunnel URL | email links, allowed origin (CORS + CSRF), Secure cookies |
| `BETA_MODE` | `true` | shared deployment: API docs off, strict config checks |
| `BETA_INVITE_REQUIRED` | `true` | signup needs an invite code |
| `MAX_DOCUMENTS_PER_USER` | `25` | caps storage and analysis cost per tester; duplicates do not count |
| `TRUSTED_PROXY_COUNT` | `2` | per-user rate limits behind Cloudflare + the Next.js proxy |

A quick tunnel gets a new URL each start. Links in emails sent before a restart
stop working, so tell testers to request a fresh one.

After the first start, check one request in `docker compose logs api` to confirm
rate limiting sees each tester's own IP, not one shared address. If every
request shows the same IP, set `TRUSTED_PROXY_COUNT` to match the real number of
proxies.

## Invite testers

Your account must be listed in `ADMIN_EMAILS` in `.env`. Signed in, open
**Admin** from the account menu (`/app/admin`). Create a code (how many signups
it allows and how many days it lasts); the page shows a link to share, of the
form `https://<tunnel>/login?mode=signup&invite=<code>`, which fills the code in
for the tester.

## Feedback

Testers use the **Feedback** button in the header. Read it on the admin page,
or download it with **Export CSV**. Feedback is deleted when its author deletes
their account.

## Switching between live email and E2E test mode

The `api` service reads its mail configuration from `.env` (real SMTP).

Before running the Playwright end-to-end suite, recreate the `api` service with
`docker-compose.e2e.yml` so `MAIL_BACKEND=console` is active and no real emails
are sent. The suite refuses to run unless the `api` reports the `console` mail
backend, including when the backend cannot be determined:

```bash
docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --force-recreate api
```

After the tests finish, restore the normal configuration:

```bash
docker compose up -d --force-recreate api
```
