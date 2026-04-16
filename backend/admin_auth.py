from __future__ import annotations

import os

from fastapi import HTTPException


def require_support_admin(x_admin_key: str | None) -> None:
    expected = os.getenv("SUPPORT_ADMIN_KEY", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Admin is not configured (SUPPORT_ADMIN_KEY)")
    if not x_admin_key or x_admin_key != expected:
        raise HTTPException(status_code=401, detail="Invalid admin key")
