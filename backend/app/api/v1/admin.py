"""Admin endpoints (user management + system inspection)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.security.jwt_handler import hash_password
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


class UserCreate(BaseModel):
    username: str
    password: str
    role: str
    country_code: str = "CO"
    hospital_id: str | None = None
    full_name: str | None = None


@router.post("/users", status_code=201)
async def create_user(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["admin"])),
) -> dict[str, Any]:
    token = str(uuid.uuid4())
    try:
        await db.execute(
            text(
                """
                INSERT INTO user_accounts
                    (user_token, username, password_hash, role, full_name, hospital_id, country_code)
                VALUES (:t, :u, :p, :r, :fn, :h, :c)
                """
            ),
            {
                "t": token, "u": body.username, "p": hash_password(body.password),
                "r": body.role, "fn": body.full_name,
                "h": body.hospital_id, "c": body.country_code,
            },
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Could not create user: {exc}") from exc
    return {"user_token": token, "username": body.username, "role": body.role}


@router.get("/users")
async def list_users(
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["admin", "auditor"])),
) -> list[dict[str, Any]]:
    rows = (
        await db.execute(
            text(
                "SELECT user_token, username, role, full_name, country_code, is_active, last_login "
                "FROM user_accounts ORDER BY username"
            )
        )
    ).fetchall()
    return [
        {
            "user_token": str(r.user_token), "username": r.username, "role": r.role,
            "full_name": r.full_name, "country_code": r.country_code,
            "is_active": r.is_active,
            "last_login": r.last_login.isoformat() if r.last_login else None,
        }
        for r in rows
    ]


@router.get("/system/health")
async def system_health(
    user: CurrentUser = Depends(require_role(["admin"])),
) -> dict[str, Any]:
    from app.core.config import settings

    return {
        "environment": settings.ENVIRONMENT,
        "llm_provider": settings.LLM_PROVIDER,
        "fl_enabled": settings.FL_ENABLED,
        "default_country": settings.DEFAULT_COUNTRY_CODE,
        "lobster_url": settings.LOBSTER_TRAP_URL,
    }
