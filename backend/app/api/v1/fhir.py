"""FHIR R4 generic CRUD endpoints.

Implements the minimal SMART on FHIR contract: GET/POST per resource type,
backed by the JSONB column in `clinical_events`.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.security.rbac import CurrentUser, require_role

router = APIRouter()

SUPPORTED_RESOURCES = {"Encounter", "Observation", "DocumentReference", "Patient", "MedicationRequest"}


@router.get("/{resource_type}/{resource_id}")
async def get_resource(
    resource_type: str,
    resource_id: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["nurse", "doctor", "admin"])),
) -> dict[str, Any]:
    if resource_type not in SUPPORTED_RESOURCES:
        raise HTTPException(status_code=400, detail=f"Resource {resource_type} not supported")
    row = (
        await db.execute(
            text(
                "SELECT fhir_resource FROM clinical_events "
                "WHERE resource_type = :rt AND resource_id = :rid"
            ),
            {"rt": resource_type, "rid": resource_id},
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    return row.fhir_resource if isinstance(row.fhir_resource, dict) else json.loads(row.fhir_resource)


@router.post("/{resource_type}")
async def create_resource(
    resource_type: str,
    resource: dict[str, Any],
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["doctor", "nurse"])),
) -> dict[str, Any]:
    if resource_type not in SUPPORTED_RESOURCES:
        raise HTTPException(status_code=400, detail=f"Resource {resource_type} not supported")
    rid = resource.get("id") or str(uuid.uuid4())
    patient_ref = resource.get("subject", {}).get("reference", "")
    patient_token = patient_ref.split("/")[-1] if patient_ref else None
    if not patient_token:
        raise HTTPException(status_code=400, detail="Resource must reference a Patient")
    resource["id"] = rid
    await db.execute(
        text(
            """
            INSERT INTO clinical_events
                (patient_token, resource_type, resource_id, fhir_resource, stage, created_by_token)
            VALUES (:p, :rt, :ri, :fr, :st, :u)
            """
        ),
        {
            "p": patient_token, "rt": resource_type, "ri": rid,
            "fr": json.dumps(resource), "st": "TRIAGE", "u": user.user_token,
        },
    )
    await db.commit()
    return {"id": rid, "resourceType": resource_type, "created": True}


@router.get("/Patient/{patient_token}/$everything")
async def patient_everything(
    patient_token: str,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["doctor", "nurse"])),
) -> dict[str, Any]:
    """FHIR $everything operation — return a Bundle of all the patient's resources."""
    rows = (
        await db.execute(
            text(
                "SELECT fhir_resource FROM clinical_events "
                "WHERE patient_token = :p ORDER BY created_at DESC LIMIT 500"
            ),
            {"p": patient_token},
        )
    ).fetchall()
    entries = [
        {"resource": r.fhir_resource if isinstance(r.fhir_resource, dict) else json.loads(r.fhir_resource)}
        for r in rows
    ]
    return {"resourceType": "Bundle", "type": "searchset", "total": len(entries), "entry": entries}
