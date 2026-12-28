#!/usr/bin/env bash
# Back up the database and the uploaded files on the server. Keeps the last 7 backups.
# Run as root. "server_backup.sh install" makes it run every night.
set -euo pipefail

dir=/var/backups/aeqi
self="$(readlink -f "$0")"

if [ "${1:-}" = install ]; then
  cat > /etc/systemd/system/aeqi-backup.service <<EOF
[Unit]
Description=Back up Aeqi
After=docker.service
[Service]
Type=oneshot
ExecStart=/usr/bin/env bash ${self}
EOF
  # Persistent: if the server was switched off at the time, run at the next start.
  cat > /etc/systemd/system/aeqi-backup.timer <<EOF
[Unit]
Description=Back up Aeqi every night
[Timer]
OnCalendar=*-*-* 20:30:00 UTC
RandomizedDelaySec=5min
Persistent=true
[Install]
WantedBy=timers.target
EOF
  systemctl daemon-reload
  systemctl enable --now aeqi-backup.timer
  exit 0
fi

umask 077
mkdir -p "$dir"
tmp="$(mktemp -d "$dir/.partial.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT

# Database first: a file uploaded in between is then only an extra, never a missing one.
docker exec clauseguard-postgres pg_dump -U clauseguard -Fc clauseguard > "$tmp/database.dump"
docker exec clauseguard-api tar -C /app/storage -czf - . > "$tmp/files.tar.gz"
docker exec -i clauseguard-postgres pg_restore --list < "$tmp/database.dump" > /dev/null
gzip -t "$tmp/files.tar.gz"

mv "$tmp" "$dir/$(date -u +%Y-%m-%dT%H%M%SZ)"
trap - EXIT
find "$dir" -mindepth 1 -maxdepth 1 -type d -name '20*' | sort | head -n -7 | xargs -r rm -rf
echo "Backup saved: $(ls "$dir" | tail -1)"
