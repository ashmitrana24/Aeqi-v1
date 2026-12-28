# Deploying Aeqi

## The website on Vercel (no app yet)

Live at https://aeqi-v1.vercel.app. Share this address: the longer `*-projects.vercel.app` ones ask visitors for a Vercel login.

Vercel hosts the web pages only. The API, worker, database, queue and Word converter need a server of their own.

1. In Vercel, choose **Add New, Project** and import the `Aeqi-v1` GitHub repository.
2. Set **Root Directory** to `frontend`. Vercel detects Next.js by itself.
3. Add no environment variables and no secrets. Click **Deploy**.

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

Fill in `ADMIN_EMAILS` and the `SMTP_` values in `.env` on the server (see `docs/EMAIL.md`), then run the last command again.

### Update

A push to `main` updates the website only. To update the server:

```bash
cd ~/aeqi && git pull && sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Never run the base `docker-compose.yml` alone on a server: it publishes the database with a known password.

## Opening the app (later)

1. Finish the account and payment check in the API, or keep signup invite-only.
2. Set up real email on the server. In `console` mode nobody receives a verification link.
3. Set up database and file backups that are stored away from the server.
4. Make rate limits see each visitor's own address. Requests that come through Vercel currently all carry Vercel's address, so visitors would share one limit.
5. In Vercel, set `INTERNAL_API_URL` to the server address and redeploy. The app opens.
6. Before inviting anyone, test a 25 MB upload through Vercel.
