"""Clinical-domain tools: code lookups, drug interactions, validation."""

from __future__ import annotations

from typing import Any

# ── Tiny embedded reference tables (real impl: pgvector + RxNorm DB) ──

_ICD10_SAMPLE: dict[str, str] = {
    "I50.9": "Heart failure, unspecified",
    "J44.1": "COPD with (acute) exacerbation",
    "I21.9": "Acute myocardial infarction, unspecified",
    "I63.9": "Cerebral infarction, unspecified",
    "E11.9": "Type 2 diabetes mellitus without complications",
    "A09": "Infectious gastroenteritis and colitis, unspecified",
    "R07.9": "Chest pain, unspecified",
    "R55": "Syncope and collapse",
}

_DRUG_INTERACTIONS: dict[tuple[str, str], dict[str, str]] = {
    ("warfarin", "aspirin"): {"severity": "MAJOR", "effect": "Increased bleeding risk."},
    ("enalapril", "spironolactone"): {"severity": "MODERATE", "effect": "Hyperkalemia risk."},
    ("metformin", "iodinated_contrast"): {
        "severity": "MAJOR",
        "effect": "Risk of contrast-induced lactic acidosis; hold metformin 48h.",
    },
}


def icd10_lookup(query: str) -> list[dict[str, str]]:
    """Naive substring lookup against an embedded sample (stub)."""
    q = query.lower()
    matches: list[dict[str, str]] = []
    for code, desc in _ICD10_SAMPLE.items():
        if q in desc.lower() or q in code.lower():
            matches.append({"code": code, "description": desc})
    return matches[:10]


def drug_interaction(drug_a: str, drug_b: str) -> dict[str, Any]:
    key = (drug_a.lower().strip(), drug_b.lower().strip())
    rev = (key[1], key[0])
    if key in _DRUG_INTERACTIONS:
        return {"interaction": True, **_DRUG_INTERACTIONS[key], "pair": list(key)}
    if rev in _DRUG_INTERACTIONS:
        return {"interaction": True, **_DRUG_INTERACTIONS[rev], "pair": list(key)}
    return {"interaction": False, "pair": list(key), "severity": None, "effect": None}


_PHYSIOLOGICAL_RANGES: dict[str, tuple[float, float]] = {
    "spo2": (0, 100),
    "heart_rate": (0, 300),
    "temperature": (30.0, 43.0),
    "respiratory_rate": (0, 60),
    "systolic_bp": (40, 300),
    "diastolic_bp": (20, 200),
}


def verify_biomarker_ranges(vitals: dict[str, Any]) -> dict[str, Any]:
    """Return per-metric validity flags for physiological ranges."""
    flags: list[dict[str, Any]] = []
    for metric, (lo, hi) in _PHYSIOLOGICAL_RANGES.items():
        if metric in vitals:
            value = float(vitals[metric])
            if value < lo or value > hi:
                flags.append(
                    {
                        "metric": metric,
                        "value": value,
                        "valid_range": [lo, hi],
                        "status": "OUT_OF_RANGE",
                    }
                )
    return {"all_valid": not flags, "violations": flags}


def cross_reference_rag(claim: str, rag_sources: list[str]) -> dict[str, Any]:
    """Stub cross-reference — in production this re-queries pgvector."""
    return {
        "claim": claim,
        "supporting_sources": rag_sources[:2],
        "evidence_grade": "E2" if rag_sources else "E3",
    }


def transcribe_audio(audio_bytes_b64: str, language: str = "es") -> dict[str, Any]:
    """Whisper transcription stub — wired to whisper.cpp in production."""
    return {
        "transcript": "[MOCK TRANSCRIPT] Paciente refiere dolor torácico opresivo de 2 horas de evolución.",
        "language": language,
        "duration_seconds": 8.4,
    }


def extract_clinical_entities(transcript: str) -> dict[str, Any]:
    return {
        "transcript": transcript,
        "entities": {
            "symptoms": ["chest pain", "2 hours duration"],
            "diagnoses_suggested": [],
            "medications_mentioned": [],
            "procedures_mentioned": [],
        },
    }


def map_to_fhir(entities: dict[str, Any], patient_token: str) -> dict[str, Any]:
    """Map extracted entities to FHIR DocumentReference (stub)."""
    return {
        "resourceType": "DocumentReference",
        "status": "current",
        "subject": {"reference": f"Patient/{patient_token}"},
        "content": [{"attachment": {"contentType": "text/plain", "data": ""}}],
        "extension": [
            {
                "url": "https://nuren.ai/fhir/extension/extracted-entities",
                "valueString": str(entities.get("entities", {})),
            }
        ],
    }


# ── ADK tool registration ──────────────────────────────────────────
try:
    from google.adk.tools import FunctionTool  # type: ignore[import-not-found]

    icd10_lookup_tool = FunctionTool(func=icd10_lookup)
    drug_interaction_tool = FunctionTool(func=drug_interaction)
    verify_biomarker_ranges_tool = FunctionTool(func=verify_biomarker_ranges)
    cross_reference_rag_tool = FunctionTool(func=cross_reference_rag)
    transcribe_audio_tool = FunctionTool(func=transcribe_audio)
    extract_clinical_entities_tool = FunctionTool(func=extract_clinical_entities)
    map_to_fhir_tool = FunctionTool(func=map_to_fhir)
except ImportError:  # pragma: no cover

    class _StubTool:
        def __init__(self, func):
            self.func = func

        def __call__(self, *args, **kwargs):
            return self.func(*args, **kwargs)

    icd10_lookup_tool = _StubTool(icd10_lookup)
    drug_interaction_tool = _StubTool(drug_interaction)
    verify_biomarker_ranges_tool = _StubTool(verify_biomarker_ranges)
    cross_reference_rag_tool = _StubTool(cross_reference_rag)
    transcribe_audio_tool = _StubTool(transcribe_audio)
    extract_clinical_entities_tool = _StubTool(extract_clinical_entities)
    map_to_fhir_tool = _StubTool(map_to_fhir)
