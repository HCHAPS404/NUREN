"""Agent invocation endpoints (debug + direct invocation)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.agents.coordinator import run_coordinator
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


class AgentInvocation(BaseModel):
    stage: str  # PRE_TRIAGE | TRIAGE_ACTIVE | POST_TRIAGE
    patient_token: str
    payload: dict[str, Any] = {}


VALID_STAGES = {"PRE_TRIAGE", "TRIAGE_ACTIVE", "POST_TRIAGE"}


@router.post("/coordinator/run")
async def coordinator_run(
    body: AgentInvocation,
    user: CurrentUser = Depends(require_role(["doctor", "nurse", "paramedic", "admin"])),
) -> dict[str, Any]:
    if body.stage not in VALID_STAGES:
        raise HTTPException(status_code=400, detail=f"Invalid stage: {body.stage}")
    return await run_coordinator(
        stage=body.stage, patient_token=body.patient_token,
        payload=body.payload, user_id=user.user_token,
    )


@router.get("/list")
async def list_agents() -> dict[str, Any]:
    return {
        "agents": [
            {"name": "TriageAgent", "model": "gemini-2.5-flash"},
            {"name": "DiagnosticAgent", "model": "gemini-2.5-pro"},
            {"name": "ValidationAgent", "model": "gemini-2.5-flash"},
            {"name": "PredictionAgent", "model": "gemini-2.5-flash"},
            {"name": "RoutingAgent", "model": "gemini-2.5-flash"},
            {"name": "VoiceNoteAgent", "model": "gemini-2.5-pro"},
        ],
        "coordinator": {"name": "NURENCoordinator", "model": "gemini-2.5-pro"},
    }
