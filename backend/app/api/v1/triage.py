"""Active triage endpoints (Stage 2)."""

from __future__ import annotations

import base64
import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.coordinator import run_coordinator
from app.agents.tools.rag_query import build_agent_context
from app.agents.tools.vision_tools import analyze_clinical_image
from app.core.database import get_db
from app.fhir.resources import create_triage_encounter, create_vital_signs_observation
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


class VitalsInput(BaseModel):
    spo2: float
    heart_rate: float
    respiratory_rate: float
    temperature: float
    systolic_bp: float | None = None
    diastolic_bp: float | None = None
    chief_complaint: str = ""
    country_code: str = "CO"


class TriageQueueItem(BaseModel):
    patient_token: str
    urgency_score: float
    mts_level: str
    wait_minutes: int
    active_alert: bool
    spo2: float
    heart_rate: float


# ── Endpoints ──────────────────────────────────────────────────────


@router.post("/analyze")
async def analyze_case(
    patient_token: str = Form(...),
    vitals_json: str = Form(...),
    image: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["nurse", "doctor", "paramedic"])),
) -> dict[str, Any]:
    try:
        vitals = VitalsInput.model_validate_json(vitals_json)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid vitals JSON: {exc}") from exc

    vision_context = ""
    vision_dump: dict[str, Any] | None = None
    if image is not None:
        b64 = base64.b64encode(await image.read()).decode("ascii")
        out = analyze_clinical_image(b64, image_type="wound", analysis_mode="cloud_full")
        vision_context = out["rag_context_string"]
        vision_dump = out["vision_result"]
        if vision_dump is not None:
            await db.execute(
                text(
                    """
                    INSERT INTO vision_analysis_log
                        (patient_token, image_type, analysis_mode, vision_result_json,
                         rag_context_string, validation_status, performed_by_token)
                    VALUES (:p, :it, :am, :vr, :rcs, :vs, :pb)
                    """
                ),
                {
                    "p": patient_token,
                    "it": vision_dump.get("image_type", "wound"),
                    "am": vision_dump.get("analysis_mode", "cloud_full"),
                    "vr": json.dumps(vision_dump),
                    "rcs": vision_context,
                    "vs": out["validation_status"],
                    "pb": user.user_token,
                },
            )

    ctx = build_agent_context(
        patient_token=patient_token,
        clinical_query=vitals.chief_complaint or "general triage",
        country_code=vitals.country_code,
        vision_context_string=vision_context,
    )

    result = await run_coordinator(
        stage="TRIAGE_ACTIVE",
        patient_token=patient_token,
        payload={
            "vitals": vitals.model_dump(),
            "country_code": vitals.country_code,
            "context": ctx["full_context"],
            "vision_context_string": vision_context,
        },
        user_id=user.user_token,
    )

    # Persist FHIR resources from the result.
    encounter = create_triage_encounter(
        patient_token,
        {
            "encounter_id": str(uuid.uuid4()),
            "urgency_score": result.get("triage", {}).get("urgency_score", 0),
            "mts_level": result.get("triage", {}).get("mts_level", "VERDE"),
            "confidence": result.get("triage", {}).get("confidence", "MEDIUM"),
            "country_code": vitals.country_code,
        },
    )
    observation = create_vital_signs_observation(patient_token, vitals.model_dump())

    await db.execute(
        text(
            """
            INSERT INTO clinical_events
                (patient_token, resource_type, resource_id, fhir_resource, stage, created_by_token)
            VALUES (:p, :rt, :ri, :fr, :st, :u)
            """
        ),
        {
            "p": patient_token,
            "rt": "Encounter",
            "ri": encounter["id"],
            "fr": json.dumps(encounter),
            "st": "TRIAGE",
            "u": user.user_token,
        },
    )
    await db.execute(
        text(
            """
            INSERT INTO clinical_events
                (patient_token, resource_type, resource_id, fhir_resource, stage, created_by_token)
            VALUES (:p, :rt, :ri, :fr, :st, :u)
            """
        ),
        {
            "p": patient_token,
            "rt": "Observation",
            "ri": observation["id"],
            "fr": json.dumps(observation),
            "st": "TRIAGE",
            "u": user.user_token,
        },
    )

    # Log the AI suggestion for human-in-the-loop tracking.
    await db.execute(
        text(
            """
            INSERT INTO ai_decision_log
                (patient_token, user_token, agent_name, ai_suggestion, doctor_action)
            VALUES (:p, :u, :a, :s, 'pending')
            """
        ),
        {
            "p": patient_token,
            "u": user.user_token,
            "a": "NURENCoordinator",
            "s": json.dumps(result),
        },
    )
    await db.commit()
    return {"result": result, "encounter_id": encounter["id"]}


@router.get("/queue", response_model=list[TriageQueueItem])
async def get_triage_queue(
    user: CurrentUser = Depends(require_role(["nurse", "doctor"])),
) -> list[TriageQueueItem]:
    """Synthetic queue — pending biomarker_readings integration."""
    return [
        TriageQueueItem(
            patient_token="11111111-aaaa-bbbb-cccc-000000000001",
            urgency_score=92.0, mts_level="ROJO", wait_minutes=2, active_alert=True,
            spo2=87, heart_rate=128,
        ),
        TriageQueueItem(
            patient_token="11111111-aaaa-bbbb-cccc-000000000002",
            urgency_score=74.0, mts_level="NARANJA", wait_minutes=18, active_alert=True,
            spo2=93, heart_rate=104,
        ),
        TriageQueueItem(
            patient_token="11111111-aaaa-bbbb-cccc-000000000003",
            urgency_score=52.0, mts_level="AMARILLO", wait_minutes=44, active_alert=False,
            spo2=96, heart_rate=88,
        ),
        TriageQueueItem(
            patient_token="11111111-aaaa-bbbb-cccc-000000000004",
            urgency_score=28.0, mts_level="VERDE", wait_minutes=78, active_alert=False,
            spo2=98, heart_rate=72,
        ),
    ]


@router.patch("/{case_id}/priority")
async def update_priority(
    case_id: str,
    new_priority: str,
    justification: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["nurse", "doctor"])),
) -> dict[str, Any]:
    """Manual priority override — always logged."""
    await db.execute(
        text(
            """
            INSERT INTO ai_decision_log
                (patient_token, user_token, agent_name, ai_suggestion, doctor_action, doctor_comment)
            VALUES (:p, :u, 'priority_override', :s, 'adjusted', :c)
            """
        ),
        {
            "p": case_id,
            "u": user.user_token,
            "s": json.dumps({"new_priority": new_priority}),
            "c": justification,
        },
    )
    await db.commit()
    return {"case_id": case_id, "new_priority": new_priority, "logged": True}


@router.websocket("/ws/queue")
async def queue_ws(ws: WebSocket) -> None:
    await ws.accept()
    try:
        while True:
            await ws.send_json({"event": "heartbeat", "queue_size": 11})
            msg = await ws.receive_text()
            await ws.send_text(f"echo:{msg}")
    except WebSocketDisconnect:
        return
