"""Voice dictation endpoints — upload, transcribe, build SOAP note."""

from __future__ import annotations

import base64
import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.tools.clinical_tools import (
    extract_clinical_entities,
    transcribe_audio,
)
from app.core.database import get_db
from app.fhir.resources import create_document_reference
from app.security.rbac import CurrentUser, require_role

router = APIRouter()


@router.post("/record")
async def upload_recording(
    patient_token: str = Form(...),
    audio: UploadFile = File(...),
    user: CurrentUser = Depends(require_role(["doctor"])),
) -> dict[str, Any]:
    data = await audio.read()
    b64 = base64.b64encode(data).decode("ascii")
    return {
        "patient_token": patient_token,
        "size_bytes": len(data),
        "uploaded": True,
        "audio_b64_preview": b64[:80] + "…",
    }


@router.post("/transcribe")
async def transcribe(
    audio_b64: str = Form(...),
    language: str = Form("es"),
    user: CurrentUser = Depends(require_role(["doctor"])),
) -> dict[str, Any]:
    return transcribe_audio(audio_b64, language=language)


@router.post("/soap")
async def build_soap_note(
    patient_token: str = Form(...),
    transcript: str = Form(...),
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role(["doctor"])),
) -> dict[str, Any]:
    entities = extract_clinical_entities(transcript)
    doc = create_document_reference(
        patient_token=patient_token,
        content_text=transcript,
        author_token=user.user_token,
        note_type="soap-progress",
    )
    await db.execute(
        text(
            """
            INSERT INTO clinical_events
                (patient_token, resource_type, resource_id, fhir_resource, stage, created_by_token)
            VALUES (:p, 'DocumentReference', :ri, :fr, 'POST_TRIAGE', :u)
            """
        ),
        {"p": patient_token, "ri": doc["id"], "fr": json.dumps(doc), "u": user.user_token},
    )
    await db.commit()
    return {
        "patient_token": patient_token,
        "entities": entities["entities"],
        "fhir_document_id": doc["id"],
        "soap_draft": {
            "S": f"Patient reports: {transcript[:160]}",
            "O": "(populate from latest vitals + labs)",
            "A": "(populate from DiagnosticAgent differentials)",
            "P": "(populate from physician orders)",
        },
    }
