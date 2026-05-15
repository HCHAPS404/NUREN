"""Request-scoped RBAC middleware.

Attaches the resolved `CurrentUser` (if any) to `request.state` so that
downstream code (audit logger, agent invocations) can consult it without
re-decoding the JWT.
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.config import settings
from app.security.jwt_handler import decode_token


class RBACMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
            try:
                payload = decode_token(token)
                request.state.user_token = payload.get("sub")
                request.state.user_role = payload.get("role")
            except Exception:
                request.state.user_token = None
                request.state.user_role = None
        else:
            request.state.user_token = None
            request.state.user_role = None

        # Surface the country code for downstream RAG selection.
        request.state.country_code = (
            request.headers.get("x-nuren-country") or settings.DEFAULT_COUNTRY_CODE
        )
        return await call_next(request)
