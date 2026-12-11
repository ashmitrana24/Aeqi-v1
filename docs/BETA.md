# Aeqi Beta Deployment & Testing Notes

## Switching Between Live Email and E2E Test Mode

When running the Docker Compose stack for beta testing with real SMTP delivery, the `api` service reads its configuration from `.env`.

Before running the Playwright end-to-end test suite, recreate the `api` service with `docker-compose.e2e.yml` so `MAIL_BACKEND=console` is active and no real emails are sent. The suite refuses to run unless the `api` reports the `console` mail backend, including when the backend cannot be determined:

```bash
docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --force-recreate api
```

After end-to-end tests finish, restore the normal configuration:

```bash
docker compose up -d --force-recreate api
```
