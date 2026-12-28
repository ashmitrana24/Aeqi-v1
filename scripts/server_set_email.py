"""Set email settings or the proxy secret in the server's .env. scripts/setup_email.ps1 uses it over SSH.

Reads one JSON object from standard input, so the password never appears in a command line
or shell history. Prints setting names only, never values.
"""

import json
import os
import sys
from pathlib import Path

ALLOWED = {
    "ADMIN_EMAILS",
    "MAIL_BACKEND",
    "PROXY_SECRET",
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_USERNAME",
    "SMTP_PASSWORD",
    "SMTP_FROM_EMAIL",
}


def main() -> int:
    env = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / ".env"
    values = {k: str(v).strip() for k, v in json.loads(sys.stdin.read().lstrip("\ufeff")).items()}
    if set(values) - ALLOWED:
        print("Refused: unknown setting name.", file=sys.stderr)
        return 1
    # Single quotes make Docker Compose take a value literally, so these three cannot be inside.
    bad = sorted(k for k, v in values.items() if not v or any(c in v for c in "'\n\r"))
    if bad:
        print(f"Refused: empty or unsupported value for {', '.join(bad)}.", file=sys.stderr)
        return 1

    kept = [
        line
        for line in env.read_text(encoding="utf-8").splitlines()
        if line.split("=", 1)[0].strip() not in values
    ]
    kept += [f"{k}='{v}'" for k, v in values.items()]
    tmp = env.with_name(env.name + ".tmp")
    tmp.unlink(missing_ok=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(kept) + "\n")
    os.replace(tmp, env)
    print("Saved: " + ", ".join(values))
    return 0


if __name__ == "__main__":
    sys.exit(main())
