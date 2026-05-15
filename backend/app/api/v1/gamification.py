"""Gamification endpoints (collaborative metrics, never punitive)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.security.rbac import CurrentUser, require_role

router = APIRouter()


@router.get("/me")
async def my_metrics(
    user: CurrentUser = Depends(require_role(["nurse", "doctor", "paramedic"])),
) -> dict[str, Any]:
    return {
        "user_token": user.user_token,
        "streak_days": 8,
        "triage_concordance_pct": 91.3,
        "alert_response_median_seconds": 38,
        "badges": [
            {"id": "rapid_response", "label": "Rapid Response", "earned_at": "2026-04-22"},
            {"id": "diagnostic_partner", "label": "Diagnostic Partner", "earned_at": "2026-05-02"},
        ],
    }


@router.get("/team")
async def team_metrics(
    user: CurrentUser = Depends(require_role(["nurse", "doctor"])),
) -> dict[str, Any]:
    return {
        "shift": "morning",
        "members": 6,
        "team_concordance_pct": 88.7,
        "team_alert_response_median_seconds": 42,
        "highlights": [
            "Maria T. — fastest response this week (24s median)",
            "Team triage concordance up 3% vs last week.",
        ],
    }
