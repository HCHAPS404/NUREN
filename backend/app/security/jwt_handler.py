"""JWT issuance and validation.

In production these tokens are signed with a rotating secret and short
expiry. The refresh-token strategy is described in `docs/architecture.md`.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.security.rbac import CurrentUser

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(
    subject: str, role: str, extras: dict[str, Any] | None = None
) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    if extras:
        to_encode.update(extras)
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {"sub": subject, "type": "refresh", "exp": expire}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


_request_user_ctx: dict[int, CurrentUser] = {}


def _set_request_user(request: Request, user: CurrentUser) -> None:
    request.state.current_user = user


async def resolve_current_user(
    request: Request | None = None,
    token: str | None = None,
) -> CurrentUser:
    """Resolve the current authenticated user from the JWT.

    Falls back to a development-only anonymous user when no token is
    provided and `ENVIRONMENT=development`. This keeps the skeleton
    usable during early bring-up; production rejects missing tokens.
    """
    # Extract token from Authorization header when Depends(oauth2_scheme)
    # hasn't already resolved it (e.g. when called by get_current_user).
    if token is None and request is not None:
        auth: str | None = request.headers.get("Authorization")
        if auth and auth.startswith("Bearer "):
            token = auth[7:]

    if token is None:
        if settings.is_production:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing bearer token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return CurrentUser(
            user_token="00000000-0000-0000-0000-000000000000",
            username="dev-anonymous",
            role="doctor",  # permissive in dev
            hospital_id=None,
            country_code=settings.DEFAULT_COUNTRY_CODE,
        )

    payload = decode_token(token)
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Wrong token type"
        )
    user = CurrentUser(
        user_token=payload["sub"],
        username=payload.get("username", payload["sub"]),
        role=payload.get("role", "patient"),
        hospital_id=payload.get("hospital_id"),
        country_code=payload.get("country_code", settings.DEFAULT_COUNTRY_CODE),
        linked_patient_token=payload.get("linked_patient_token"),
    )
    if request is not None:
        _set_request_user(request, user)
    return user
