from __future__ import annotations

from uuid import uuid4

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

SUPPORT_USER_COOKIE = "support_user_id"


class SupportUserMiddleware(BaseHTTPMiddleware):
    """Assign a stable anonymous user id (cookie) for support chat and tickets."""

    async def dispatch(self, request: Request, call_next) -> Response:
        uid = request.cookies.get(SUPPORT_USER_COOKIE) or str(uuid4())
        request.state.support_user_id = uid
        response = await call_next(request)
        if not request.cookies.get(SUPPORT_USER_COOKIE):
            response.set_cookie(
                key=SUPPORT_USER_COOKIE,
                value=uid,
                httponly=True,
                samesite="lax",
                max_age=365 * 24 * 3600,
                path="/",
            )
        return response
