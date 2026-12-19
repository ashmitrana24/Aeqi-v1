"""CLI to claim documents owned by the legacy user account.

Usage:
    python -m clauseguard.auth.claim_legacy --email user@example.com
"""

from __future__ import annotations

import argparse
import logging
import sys
import uuid

from sqlalchemy import select, update

from clauseguard.db.models import Document, User
from clauseguard.db.session import get_session

logger = logging.getLogger("clauseguard.auth.claim_legacy")

LEGACY_USER_ID = uuid.UUID("80e3c544-7935-5147-925a-df3eb2f56b3b")
LEGACY_EMAIL = "legacy@local.invalid"


def claim_legacy_documents(email: str) -> int:
    """Move all documents owned by legacy@local.invalid to user with *email*.

    Returns number of documents reassigned.
    Raises ValueError if target user not found.
    """
    normalized_email = email.strip().lower()
    with get_session() as session:
        target_user = session.execute(
            select(User).where(
                User.email == normalized_email,
                User.deleted_at.is_(None),
            )
        ).scalar_one_or_none()

        if target_user is None:
            raise ValueError(f"Target user with email '{normalized_email}' not found.")

        # Find legacy user id
        legacy_user = session.execute(
            select(User).where(
                (User.id == LEGACY_USER_ID) | (User.email == LEGACY_EMAIL)
            )
        ).scalar_one_or_none()

        if legacy_user is None:
            # If no legacy user exists, no documents to claim
            return 0

        # Update documents
        res = session.execute(
            update(Document)
            .where(Document.user_id == legacy_user.id)
            .values(user_id=target_user.id)
        )
        count = res.rowcount
        session.commit()
        return count


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(
        description="Claim Aeqi legacy documents for a registered user account."
    )
    parser.add_argument(
        "--email",
        type=str,
        required=True,
        help="Email address of the real account to transfer legacy documents to.",
    )
    args = parser.parse_args()

    try:
        count = claim_legacy_documents(args.email)
        print(f"Successfully claimed {count} legacy document(s) for '{args.email.strip().lower()}'.")  # noqa: T201
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)  # noqa: T201
        sys.exit(1)
    except Exception as exc:  # noqa: BLE001 - CLI top level: report and exit 2
        print(f"Unexpected error: {exc}", file=sys.stderr)  # noqa: T201
        sys.exit(2)


if __name__ == "__main__":
    main()
