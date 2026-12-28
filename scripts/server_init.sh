#!/usr/bin/env bash
# Create .env on the server with random secrets. Prints no secret and never overwrites a file.
# Usage: scripts/server_init.sh <api-domain> <website-url>
set -euo pipefail
cd "$(dirname "$0")/.."

api_domain="${1:?usage: scripts/server_init.sh <api-domain> <website-url>}"
website_url="${2:?usage: scripts/server_init.sh <api-domain> <website-url>}"

if [ -e .env ]; then
  echo ".env already exists; nothing changed." >&2
  exit 1
fi

umask 077
cat > .env <<EOF
API_DOMAIN=${api_domain}
PUBLIC_BASE_URL=${website_url}
POSTGRES_PASSWORD=$(openssl rand -hex 32)
SECRET_KEY=$(openssl rand -hex 32)
# INTERNAL_API_URL in Vercel is https://<api-domain>/<this value>
PROXY_SECRET=$(openssl rand -hex 32)

# Fill these in by hand (see docs/EMAIL.md). With "console", emails are saved to a file
# on the server and nobody receives them.
ADMIN_EMAILS=
MAIL_BACKEND=console
SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
EOF
echo "Created .env. Only this user can read it."
