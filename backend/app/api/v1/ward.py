"""Ward / post-triage endpoints (Stage 3).

Continuous biomarker monitoring + on-demand deterioration prediction +
WebSocket stream of fresh vitals.
"""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.agents.tools.biomarker_tools import (
    get_ews_score,
    get_timeseries,
    get_vitals,
)
from app.agents.tools.ml_tools import predict_deterioration
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


@router.get("/{patient_token}/vitals")
async def latest_vitals(
    patient_token: str,
    user: CurrentUser = Depends(require_role(["nurse", "doctor"])),
) -> dict[str, Any]:
    return get_vitals(patient_token)


@router.get("/{patient_token}/timeseries")
async def time_series(
    patient_token: str,
    hours: int = 24,
    user: CurrentUser = Depends(require_role(["nurse", "doctor"])),
) -> dict[str, Any]:
    return {"patient_token": patient_token, "hours": hours, "series": get_timeseries(patient_token, hours=hours)}


@router.get("/{patient_token}/news2")
async def news2(
    patient_token: str,
    user: CurrentUser = Depends(require_role(["nurse", "doctor"])),
) -> dict[str, Any]:
    return get_ews_score(patient_token)


@router.post("/{patient_token}/predict")
async def predict_deterioration_endpoint(
    patient_token: str,
    hours_since_admission: int = 0,
    icu_flag: bool = False,
    user: CurrentUser = Depends(require_role(["nurse", "doctor"])),
) -> dict[str, Any]:
    return predict_deterioration(patient_token, hours_since_admission=hours_since_admission, icu_flag=icu_flag)


@router.websocket("/ws/vitals/{patient_token}")
async def vitals_ws(ws: WebSocket, patient_token: str) -> None:
    await ws.accept()
    try:
        while True:
            await ws.send_json(get_vitals(patient_token))
            await asyncio.sleep(2.0)
    except WebSocketDisconnect:
        return
