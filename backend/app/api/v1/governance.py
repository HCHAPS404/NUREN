"""Governance dashboard endpoints.

Reads metrics directly from the Lobster Trap proxy and from the
`ai_decision_log` table. Restricted to admins and auditors.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


@router.get("/metrics")
async def governance_metrics(
    user: CurrentUser = Depends(require_role(["admin", "auditor", "doctor"])),
) -> dict[str, Any]:
    """Fetch live metrics from Lobster Trap (with on-disk fallback)."""
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(f"{settings.LOBSTER_TRAP_URL}/metrics")
        if r.status_code == 200:
            return {"source": "live", "metrics": r.json()}
    except Exception:
        pass
    path = Path(settings.LOBSTER_GOVERNANCE_METRICS)
    if path.exists():
        return {"source": "disk", "metrics": json.loads(path.read_text(encoding="utf-8"))}
    return {"source": "unavailable", "metrics": {}}


@router.get("/audit/recent")
async def audit_recent(
    limit: int = 50,
    user: CurrentUser = Depends(require_role(["admin", "auditor"])),
) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            r = await client.get(
                f"{settings.LOBSTER_TRAP_URL}/audit/tail", params={"lines": limit}
            )
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"entries": []}


@router.get("/decisions")
async def decision_log(
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["admin", "auditor", "doctor"])),
) -> dict[str, Any]:
    rows = (
        await db.execute(
            text(
                "SELECT id, patient_token, user_token, agent_name, doctor_action, decided_at "
                "FROM ai_decision_log ORDER BY decided_at DESC LIMIT :l"
            ),
            {"l": min(limit, 500)},
        )
    ).fetchall()
    return {
        "decisions": [
            {
                "id": str(r.id),
                "patient_token": str(r.patient_token),
                "user_token": str(r.user_token),
                "agent_name": r.agent_name,
                "doctor_action": r.doctor_action,
                "decided_at": r.decided_at.isoformat() if r.decided_at else None,
            }
            for r in rows
        ]
    }
