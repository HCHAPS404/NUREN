"""Multi-factor authentication helpers (TOTP, FIDO2 stub).

TOTP secrets are stored encrypted in `user_accounts.totp_secret`. The
production deployment is expected to integrate FIDO2 via WebAuthn — the
stub returned here matches the contract used by the front-end.
"""

from __future__ import annotations

import base64
import os

import pyotp


def generate_totp_secret() -> str:
    """Generate a new base32 secret suitable for TOTP authenticator apps."""
    return pyotp.random_base32()


def provisioning_uri(secret: str, username: str, issuer: str = "NUREN") -> str:
    return pyotp.totp.TOTP(secret).provisioning_uri(name=username, issuer_name=issuer)


def verify_totp(secret: str, code: str, valid_window: int = 1) -> bool:
    if not secret or not code:
        return False
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=valid_window)


def generate_recovery_codes(n: int = 8) -> list[str]:
    """Generate one-time recovery codes (presented to user once, hashed at rest)."""
    return [base64.b32encode(os.urandom(5)).decode("ascii").rstrip("=") for _ in range(n)]
