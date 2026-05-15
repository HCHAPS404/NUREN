"""Structured request-level audit logger.

Logs one JSON line per request including:
  - timestamp, method, path, status
  - user_token, user_role, country_code
  - duration_ms, response_size_bytes
  - x-lobster-flags (if propagated from the LLM proxy)

PHI is sanitized via `tokenize_text` before being written.
"""

from __future__ import annotations

import time

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.security.phi_tokenizer import tokenize_text

logger = structlog.get_logger("nuren.audit")


class AuditLoggerMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - started) * 1000)

        logger.info(
            "request",
            method=request.method,
            path=tokenize_text(request.url.path),
            status=response.status_code,
            user_token=getattr(request.state, "user_token", None),
            user_role=getattr(request.state, "user_role", None),
            country_code=getattr(request.state, "country_code", None),
            duration_ms=duration_ms,
            lobster_flags=response.headers.get("x-lobster-flags"),
            lobster_latency_ms=response.headers.get("x-lobster-latency-ms"),
        )
        response.headers["x-request-duration-ms"] = str(duration_ms)
        return response
