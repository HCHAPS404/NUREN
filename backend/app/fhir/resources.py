"""FHIR R4 resource builders.

Every clinical event in NUREN is persisted as a FHIR R4 JSON document in
`clinical_events.fhir_resource`. These builders are the canonical
representation.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

MTS_TO_SNOMED: dict[str, str] = {
    "ROJO": "720740001",      # Triage category immediate
    "NARANJA": "720741002",   # Triage category very urgent
    "AMARILLO": "720742009",  # Triage category urgent
    "VERDE": "720743004",     # Triage category standard
    "AZUL": "720744005",      # Triage category non-urgent
}

NUREN_EXTENSION_BASE = "https://nuren.ai/fhir/extension"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_triage_encounter(patient_token: str, triage_data: dict[str, Any]) -> dict[str, Any]:
    return {
        "resourceType": "Encounter",
        "id": triage_data.get("encounter_id", str(uuid.uuid4())),
        "status": "in-progress",
        "class": {
            "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
            "code": "EMER",
            "display": "emergency",
        },
        "priority": {
            "coding": [
                {
                    "system": "http://snomed.info/sct",
                    "code": MTS_TO_SNOMED.get(triage_data.get("mts_level", "VERDE"), MTS_TO_SNOMED["VERDE"]),
                    "display": triage_data.get("mts_level", "VERDE"),
                }
            ]
        },
        "subject": {"reference": f"Patient/{patient_token}"},
        "period": {"start": triage_data.get("timestamp", _now_iso())},
        "extension": [
            {
                "url": f"{NUREN_EXTENSION_BASE}/ai-urgency-score",
                "valueDecimal": triage_data.get("urgency_score", 0),
            },
            {
                "url": f"{NUREN_EXTENSION_BASE}/ai-triage-agent-version",
                "valueString": triage_data.get("agent_version", "TriageAgent@v4.0"),
            },
            {
                "url": f"{NUREN_EXTENSION_BASE}/ai-confidence",
                "valueString": triage_data.get("confidence", "MEDIUM"),
            },
            {
                "url": f"{NUREN_EXTENSION_BASE}/human-validated",
                "valueBoolean": bool(triage_data.get("human_validated", False)),
            },
            {
                "url": f"{NUREN_EXTENSION_BASE}/country-rag-used",
                "valueCode": triage_data.get("country_code", "CO"),
            },
        ],
    }


def create_vital_signs_observation(patient_token: str, vitals: dict[str, Any]) -> dict[str, Any]:
    components: list[dict[str, Any]] = []
    loinc_map = {
        "spo2": ("59408-5", "Oxygen saturation in arterial blood by Pulse oximetry", "%"),
        "heart_rate": ("8867-4", "Heart rate", "/min"),
        "respiratory_rate": ("9279-1", "Respiratory rate", "/min"),
        "temperature": ("8310-5", "Body temperature", "Cel"),
        "systolic_bp": ("8480-6", "Systolic blood pressure", "mm[Hg]"),
        "diastolic_bp": ("8462-4", "Diastolic blood pressure", "mm[Hg]"),
    }
    for metric, (code, display, unit) in loinc_map.items():
        if metric not in vitals:
            continue
        components.append(
            {
                "code": {
                    "coding": [{"system": "http://loinc.org", "code": code, "display": display}]
                },
                "valueQuantity": {
                    "value": vitals[metric],
                    "unit": unit,
                    "system": "http://unitsofmeasure.org",
                    "code": unit,
                },
            }
        )

    return {
        "resourceType": "Observation",
        "id": str(uuid.uuid4()),
        "status": "final",
        "category": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                        "code": "vital-signs",
                    }
                ]
            }
        ],
        "code": {
            "coding": [
                {"system": "http://loinc.org", "code": "85353-1", "display": "Vital signs panel"}
            ]
        },
        "subject": {"reference": f"Patient/{patient_token}"},
        "effectiveDateTime": vitals.get("timestamp", _now_iso()),
        "component": components,
    }


def create_document_reference(
    patient_token: str,
    content_text: str,
    author_token: str,
    note_type: str = "clinical-note",
) -> dict[str, Any]:
    import base64

    return {
        "resourceType": "DocumentReference",
        "id": str(uuid.uuid4()),
        "status": "current",
        "type": {
            "coding": [
                {"system": "http://loinc.org", "code": "11506-3", "display": "Progress note"}
            ]
        },
        "subject": {"reference": f"Patient/{patient_token}"},
        "date": _now_iso(),
        "author": [{"reference": f"Practitioner/{author_token}"}],
        "content": [
            {
                "attachment": {
                    "contentType": "text/plain",
                    "data": base64.b64encode(content_text.encode("utf-8")).decode("ascii"),
                }
            }
        ],
        "extension": [
            {
                "url": f"{NUREN_EXTENSION_BASE}/note-type",
                "valueString": note_type,
            }
        ],
    }
