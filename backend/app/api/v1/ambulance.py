"""Pre-triage / ambulance endpoints (Stage 1).

Covers: case activation, edge sync, routing recommendation, pre-alert send.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.coordinator import run_coordinator
from app.agents.tools.routing_tools import calculate_eta, get_hospital_capacity
from app.core.database import get_db
from app.edge_facade import get_edge_engine
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


class AmbulanceCase(BaseModel):
    patient_token: str
    country_code: str = "CO"
    vitals: dict[str, Any]
    image_b64: str | None = None
    voice_transcript: str | None = None
    offline_synced: bool = False


class EdgeSyncBatch(BaseModel):
    cases: list[AmbulanceCase]


@router.post("/case")
async def create_case(
    body: AmbulanceCase,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["paramedic"])),
) -> dict[str, Any]:
    edge = get_edge_engine()
    edge_result = edge.score_urgency(body.vitals).to_dict()

    coord_result = await run_coordinator(
        stage="PRE_TRIAGE",
        patient_token=body.patient_token,
        payload={
            "vitals": body.vitals,
            "country_code": body.country_code,
            "vision_context_string": "",
        },
        user_id=user.user_token,
    )

    await db.execute(
        text(
            """
            INSERT INTO ai_decision_log
                (patient_token, user_token, agent_name, ai_suggestion, doctor_action)
            VALUES (:p, :u, 'ambulance_pre_triage', :s, 'pending')
            """
        ),
        {"p": body.patient_token, "u": user.user_token, "s": json.dumps(coord_result)},
    )
    await db.commit()

    return {
        "edge_result": edge_result,
        "cloud_result": coord_result,
        "pre_alert_sent": coord_result.get("routing", {}).get("pre_alert_sent", False),
    }


@router.post("/sync")
async def sync_offline_batch(
    batch: EdgeSyncBatch,
    user: CurrentUser = Depends(require_role(["paramedic"])),
) -> dict[str, Any]:
    """Bulk upload cases captured offline. Returns refined cloud analysis."""
    results: list[dict[str, Any]] = []
    for case in batch.cases:
        results.append(
            await run_coordinator(
                stage="PRE_TRIAGE",
                patient_token=case.patient_token,
                payload={
                    "vitals": case.vitals,
                    "country_code": case.country_code,
                    "vision_context_string": "",
                },
                user_id=user.user_token,
            )
        )
    return {"synced": len(results), "results": results}


@router.get("/routing")
async def routing_recommendation(
    country_code: str = "CO",
    lat: float = 4.65,
    lng: float = -74.08,
) -> dict[str, Any]:
    hospitals = get_hospital_capacity(country_code)
    enriched = []
    for h in hospitals:
        eta = calculate_eta(lat, lng, h["hospital_id"])
        enriched.append({**h, **eta})
    return {"hospitals": enriched, "origin": {"lat": lat, "lng": lng}}
