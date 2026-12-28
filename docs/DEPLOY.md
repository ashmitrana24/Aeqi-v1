# Deploying Aeqi

## The website on Vercel

Live at https://aeqi-v1.vercel.app. Share this address: the longer `*-projects.vercel.app` ones ask visitors for a Vercel login.

Vercel hosts the web pages only. The API, worker, database, queue and Word converter need a server of their own.

1. In Vercel, choose **Add New, Project** and import the `Aeqi-v1` GitHub repository.
2. Set **Root Directory** to `frontend`. Vercel detects Next.js by itself.
3. Click **Deploy**. Without `INTERNAL_API_URL` only the public pages open; see [Opening the app](#opening-the-app).

Every later push to `main` deploys automatically.

With no `INTERNAL_API_URL`, a Vercel build publishes the public pages only. Every sign-in and app link goes to `/opening-soon`, and `/api` is not proxied. To get the same result anywhere else, build with `NEXT_PUBLIC_APP_OPEN=false`.

The free Vercel plan is for personal, non-commercial use. Taking payments needs a paid plan.

## The server

The API, worker, database, queue and Word converter run on one Ubuntu server (Azure for Students, `B2ls_v2`, 4 GB) at `https://aeqi-api.centralindia.cloudapp.azure.com`. `docker-compose.prod.yml` closes every port except Caddy's 80 and 443, makes signup invite-only and turns Ask off.

### First setup

Install Docker, open ports 80 and 443, and point a DNS name at the server. Then:

```bash
git clone https://github.com/ashmitrana24/Aeqi-v1.git ~/aeqi && cd ~/aeqi
bash scripts/server_init.sh <api-domain> <website-url>   # creates .env with random secrets
sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Then set up email from your own computer. This asks for the addresses and the Gmail App Password, and sends a test email:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_email.ps1
```

Turn on the nightly backup:

```bash
sudo bash scripts/server_backup.sh install
```

### Who can reach the API

Only `/healthz` is public. Everything else answers on `https://<api-domain>/<PROXY_SECRET>/`, which only Vercel knows. Vercel tells the server each visitor's real address, so rate limits apply per visitor. Treat the full address as a secret.

### Backups

`scripts/server_backup.sh` saves the database and uploaded files to `/var/backups/aeqi` every night and keeps seven copies. They are on the same server, so they do not help if the server itself is lost. To check one, restore it into a separate database:

```bash
sudo docker exec clauseguard-postgres createdb -U clauseguard restore_test
sudo cat /var/backups/aeqi/<date>/database.dump | sudo docker exec -i clauseguard-postgres pg_restore -U clauseguard -d restore_test --exit-on-error
```

### Update

A push to `main` updates the website only. To update the server:

```bash
cd ~/aeqi && git pull && sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Never run the base `docker-compose.yml` alone on a server: it publishes the database with a known password.

## Opening the app

The app has been open to invited people since 2026-12-28. Signup needs an invite code, which an admin creates at `/app/admin`.

- **Open:** in Vercel, set `INTERNAL_API_URL` for Production to `https://<api-domain>/<PROXY_SECRET>`, stored as a secret, and redeploy. Do not set it for Preview: test builds would then use the live server.
- **Close:** delete that setting and redeploy. Visitors see `/opening-soon` again.

Still to do before real client contracts or open signup:

1. Copy the backups to a place away from the server.
2. Build the account and payment check in the API.

Checked through a private Vercel preview on 2026-12-28: a 25 MB upload is accepted, and the server sees each visitor's own address even when the visitor sends fake address headers.
