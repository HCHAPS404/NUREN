"""Role-Based Access Control matrix.

The single source of truth for who can do what in NUREN. Every API
endpoint MUST declare its permissions through `require_role(...)` or
`require_permission(...)`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from fastapi import Depends, HTTPException, status

Role = Literal[
    "patient",
    "legal_representative",
    "paramedic",
    "nurse",
    "doctor",
    "admin",
    "auditor",
]

ROLE_PERMISSIONS: dict[str, dict[str, list[str]]] = {
    "patient": {
        "own_summary": ["read"],
        "own_consents": ["read", "sign"],
    },
    "legal_representative": {
        "patient_summary": ["read"],
        "consents": ["read", "sign"],
        "medical_decisions": ["authorize"],
        "discharge_summary": ["read", "download"],
    },
    "paramedic": {
        "patients": ["create", "read_own_cases"],
        "biomarkers": ["create", "read"],
        "images": ["create"],
        "routing": ["read", "confirm"],
        "agents:triage": ["invoke"],
        "agents:routing": ["invoke"],
        "vision:analyze": ["invoke"],
    },
    "nurse": {
        "patients": ["read", "update_vitals"],
        "triage_queue": ["read", "update_priority"],
        "biomarkers": ["create", "read"],
        "images": ["create", "read"],
        "agents:triage": ["invoke"],
        "vision:analyze": ["invoke"],
        "gamification": ["read_own", "read_team"],
        "notifications": ["send"],
    },
    "doctor": {
        "patients": ["read", "update_clinical"],
        "diagnoses": ["create", "read", "update"],
        "medications": ["prescribe", "read"],
        "triage_queue": ["read", "override"],
        "agents:all": ["invoke"],
        "ai_suggestions": ["validate", "reject"],
        "discharge": ["authorize"],
        "phi_detokenize": ["read"],
        "voice_notes": ["create", "read", "sign"],
        "vision:analyze": ["invoke"],
        "vision:override": ["invoke"],
        "gamification": ["read_own", "read_team"],
    },
    "admin": {
        "user_management": ["create", "read", "update", "deactivate"],
        "system_config": ["read", "update"],
        "audit_logs": ["read"],
        "governance_dashboard": ["read"],
        "phi_raw": ["DENY"],
    },
    "auditor": {
        "audit_logs": ["read"],
        "governance_dashboard": ["read"],
        "lobstertrap_metrics": ["read"],
        "ai_decision_log": ["read"],
    },
}


@dataclass
class CurrentUser:
    user_token: str
    username: str
    role: Role
    hospital_id: str | None
    country_code: str
    linked_patient_token: str | None = None


# Lazy import to break circular dependency (jwt_handler also imports rbac for types)
async def get_current_user() -> CurrentUser:
    from app.security.jwt_handler import resolve_current_user  # noqa: PLC0415

    return await resolve_current_user()


def require_role(allowed_roles: list[Role]):
    """Dependency factory: ensure the current user has one of the allowed roles."""

    async def dependency(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' is not permitted for this resource.",
            )
        return current_user

    return dependency


def require_permission(resource: str, action: str):
    """Dependency factory: ensure the user's role has `action` on `resource`."""

    async def dependency(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        perms = ROLE_PERMISSIONS.get(current_user.role, {})
        actions = perms.get(resource, [])
        if "DENY" in actions or action not in actions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {current_user.role} cannot {action} on {resource}",
            )
        return current_user

    return dependency
