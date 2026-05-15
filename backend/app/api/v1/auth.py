"""Authentication & MFA endpoints.

Flow:
  1. POST /login           — username + password → access + refresh + mfa_required
  2. POST /mfa/verify      — TOTP code → final access token
  3. POST /refresh         — refresh token → new access token
  4. POST /mfa/enroll      — generate TOTP secret + provisioning URI
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.security.jwt_handler import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.security.mfa import generate_totp_secret, provisioning_uri, verify_totp

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    user_token: str
    mfa_required: bool


class MFAVerifyRequest(BaseModel):
    user_token: str
    code: str


class MFAEnrollResponse(BaseModel):
    secret: str
    provisioning_uri: str
    qr_url: str


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)) -> LoginResponse:
    row = (
        await db.execute(
            text(
                "SELECT user_token, password_hash, role, country_code, hospital_id, totp_secret, is_active "
                "FROM user_accounts WHERE username = :u"
            ),
            {"u": body.username},
        )
    ).first()
    if row is None or not row.is_active or not verify_password(body.password, row.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    extras = {
        "username": body.username,
        "country_code": row.country_code,
        "hospital_id": str(row.hospital_id) if row.hospital_id else None,
    }
    access = create_access_token(str(row.user_token), row.role, extras)
    refresh = create_refresh_token(str(row.user_token))
    await db.execute(
        text("UPDATE user_accounts SET last_login = :ts WHERE user_token = :uid"),
        {"ts": datetime.now(timezone.utc), "uid": row.user_token},
    )
    await db.commit()
    return LoginResponse(
        access_token=access,
        refresh_token=refresh,
        role=row.role,
        user_token=str(row.user_token),
        mfa_required=bool(row.totp_secret),
    )


@router.post("/mfa/verify")
async def mfa_verify(body: MFAVerifyRequest, db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    row = (
        await db.execute(
            text("SELECT totp_secret, role, country_code FROM user_accounts WHERE user_token = :u"),
            {"u": body.user_token},
        )
    ).first()
    if row is None or not row.totp_secret or not verify_totp(row.totp_secret, body.code):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA code")
    token = create_access_token(body.user_token, row.role, {"country_code": row.country_code, "mfa": True})
    return {"access_token": token, "token_type": "bearer"}


@router.post("/mfa/enroll", response_model=MFAEnrollResponse)
async def mfa_enroll(user_token: str, db: AsyncSession = Depends(get_db)) -> MFAEnrollResponse:
    secret = generate_totp_secret()
    row = (
        await db.execute(
            text("SELECT username FROM user_accounts WHERE user_token = :u"),
            {"u": user_token},
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")
    await db.execute(
        text("UPDATE user_accounts SET totp_secret = :s WHERE user_token = :u"),
        {"s": secret, "u": user_token},
    )
    await db.commit()
    uri = provisioning_uri(secret, row.username)
    return MFAEnrollResponse(
        secret=secret,
        provisioning_uri=uri,
        qr_url=f"https://api.qrserver.com/v1/create-qr-code/?data={uri}&size=200x200",
    )


@router.post("/refresh", response_model=LoginResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)) -> LoginResponse:
    payload = decode_token(body.refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=400, detail="Not a refresh token")
    user_token = payload["sub"]
    row = (
        await db.execute(
            text("SELECT username, role, country_code, hospital_id FROM user_accounts WHERE user_token = :u"),
            {"u": user_token},
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="User no longer exists")
    extras = {
        "username": row.username,
        "country_code": row.country_code,
        "hospital_id": str(row.hospital_id) if row.hospital_id else None,
    }
    access = create_access_token(user_token, row.role, extras)
    new_refresh = create_refresh_token(user_token)
    return LoginResponse(
        access_token=access,
        refresh_token=new_refresh,
        role=row.role,
        user_token=user_token,
        mfa_required=False,
    )


@router.get("/me")
async def me_endpoint() -> dict[str, str]:
    """Quick stub returning the configured environment for the frontend bootstrap."""
    from app.core.config import settings

    return {"environment": settings.ENVIRONMENT, "default_country": settings.DEFAULT_COUNTRY_CODE}
