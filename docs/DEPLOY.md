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

## Opening the app (later)

1. Run the backend on a server and give it an HTTPS address.
2. In Vercel, set `INTERNAL_API_URL` to that address and redeploy. The app opens.
3. Before inviting anyone, test a 25 MB upload through Vercel and check that `TRUSTED_PROXY_COUNT` gives each visitor's own address.
