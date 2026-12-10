"""Send a short test email using current Aeqi settings.

Usage:
    python -m clauseguard.mail.send_test --to user@example.com
"""

from __future__ import annotations

import argparse
import sys

from clauseguard.auth.mailer import get_mailer
from clauseguard.config import get_settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Send a short Aeqi test email.")
    parser.add_argument("--to", required=True, help="Recipient email address")
    args = parser.parse_args(argv)

    try:
        cfg = get_settings()
        mailer = get_mailer(cfg)
        base = cfg.frontend_base_url.rstrip("/")
        mailer.send_mail(
            to_email=args.to,
            subject="Aeqi: Test email",
            body="This is a test email from Aeqi to verify mail delivery.",
            link=base,
            raw_token="test",
        )
        sys.stdout.write("SENT OK\n")
        return 0
    except Exception as exc:
        sys.stdout.write(f"{type(exc).__name__}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
