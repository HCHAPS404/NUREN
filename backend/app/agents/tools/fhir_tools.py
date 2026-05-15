"""ADK tools for FHIR resource creation and retrieval (stub)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.fhir.resources import (
    create_document_reference,
    create_triage_encounter,
    create_vital_signs_observation,
)


def get_patient_history(patient_token: str) -> dict[str, Any]:
    """Return a synthetic past-encounters summary (stub)."""
    return {
        "patient_token": patient_token,
        "encounters": [
            {
                "encounter_id": str(uuid.uuid4()),
                "stage": "POST_TRIAGE",
                "date": "2025-11-12T08:30:00Z",
                "diagnoses": ["I50.9 — Heart failure, unspecified"],
            }
        ],
        "active_problems": ["Hypertension", "Type 2 diabetes"],
        "allergies": ["penicillin (urticaria)"],
        "current_medications": ["enalapril 20mg q24h", "metformin 850mg q12h"],
    }


def create_observation(patient_token: str, vitals: dict[str, Any]) -> dict[str, Any]:
    return create_vital_signs_observation(patient_token, vitals)


def create_document_reference_resource(
    patient_token: str, content_text: str, author_token: str
) -> dict[str, Any]:
    return create_document_reference(patient_token, content_text, author_token)


def create_encounter(patient_token: str, triage_data: dict[str, Any]) -> dict[str, Any]:
    triage_data.setdefault("encounter_id", str(uuid.uuid4()))
    triage_data.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    return create_triage_encounter(patient_token, triage_data)


# ── ADK tool registration ──────────────────────────────────────────
try:
    from google.adk.tools import FunctionTool  # type: ignore[import-not-found]

    get_patient_history_tool = FunctionTool(func=get_patient_history)
    create_observation_tool = FunctionTool(func=create_observation)
    create_document_reference_tool = FunctionTool(func=create_document_reference_resource)
    create_encounter_tool = FunctionTool(func=create_encounter)
except ImportError:  # pragma: no cover

    class _StubTool:
        def __init__(self, func):
            self.func = func

        def __call__(self, *args, **kwargs):
            return self.func(*args, **kwargs)

    get_patient_history_tool = _StubTool(get_patient_history)
    create_observation_tool = _StubTool(create_observation)
    create_document_reference_tool = _StubTool(create_document_reference_resource)
    create_encounter_tool = _StubTool(create_encounter)
