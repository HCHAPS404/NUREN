"""PHI tokenization utilities.

We never log raw PHI. This module provides:
  • `tokenize_text(text)` — best-effort regex replacement of PHI patterns
  • `PHITokenizationMiddleware` — sanitizes request/response bodies before
    they reach the log stream

A separate, encrypted mapping table (`patients.encrypted_identity`) stores
the real identity, only readable by users with the `phi_detokenize`
permission.
"""

from __future__ import annotations

import re

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

PHI_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b\d{8,10}\b"), "[ID_TOKEN]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN_TOKEN]"),
    (re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"), "[CPF_TOKEN]"),
    (
        re.compile(r"\b[A-Z][a-záéíóúñ]+\s+[A-Z][a-záéíóúñ]+(?:\s+[A-Z][a-záéíóúñ]+)*\b"),
        "[NOMBRE_TOKEN]",
    ),
    (
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "[EMAIL_TOKEN]",
    ),
    (re.compile(r"\b(\+?57|1)[\s-]?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{4}\b"), "[PHONE_TOKEN]"),
]


def tokenize_text(text: str) -> str:
    """Replace PHI-like substrings with neutral tokens.

    This is intentionally aggressive: false-positive tokenization in logs
    is preferable to PHI leakage.
    """
    sanitized = text
    for pattern, replacement in PHI_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class PHITokenizationMiddleware(BaseHTTPMiddleware):
    """Annotate the request scope with a flag so downstream log
    processors know they must sanitize.

    The actual sanitization happens at the structlog processor level
    (see `app.middleware.audit_logger`).
    """

    async def dispatch(self, request: Request, call_next):
        request.state.requires_phi_sanitization = True
        return await call_next(request)
