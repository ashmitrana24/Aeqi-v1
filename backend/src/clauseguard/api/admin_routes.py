"""Admin-only routes. Every route here depends on ``require_admin``."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from clauseguard.auth.deps import require_admin
from clauseguard.db.models import User

admin_router = APIRouter(prefix="/v1/admin", tags=["Admin"])


@admin_router.get("/whoami", include_in_schema=False)
def admin_whoami(_admin: Annotated[User, Depends(require_admin)]) -> dict[str, bool]:
    """Lets an operator check that ADMIN_EMAILS is configured for their account."""
    return {"admin": True}
