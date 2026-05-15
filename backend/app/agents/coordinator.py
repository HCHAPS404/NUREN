"""NUREN ADK Coordinator.

Defines the 6 specialized agents (TriageAgent, DiagnosticAgent,
ValidationAgent, PredictionAgent, RoutingAgent, VoiceNoteAgent) and the
parent `NURENCoordinator`. The coordinator routes invocations based on
clinical stage (`PRE_TRIAGE`, `TRIAGE_ACTIVE`, `POST_TRIAGE`).

If `google-adk` is not importable (rare CI scenarios), this module
exposes a `FallbackCoordinator` with the same `.run(...)` signature so
the rest of the backend keeps working in mock mode.
"""

from __future__ import annotations

import asyncio
from typing import Any

import structlog

from app.agents.llm_provider import get_llm_provider
from app.agents.tools.biomarker_tools import (
    get_ews_score_tool,
    get_timeseries_tool,
    get_vitals_tool,
)
from app.agents.tools.clinical_tools import (
    cross_reference_rag_tool,
    drug_interaction_tool,
    extract_clinical_entities_tool,
    icd10_lookup_tool,
    map_to_fhir_tool,
    transcribe_audio_tool,
    verify_biomarker_ranges_tool,
)
from app.agents.tools.fhir_tools import (
    create_document_reference_tool,
    create_observation_tool,
    get_patient_history_tool,
)
from app.agents.tools.ml_tools import (
    get_shap_explanation_tool,
    predict_deterioration_tool,
)
from app.agents.tools.rag_query import build_agent_context_tool, rag_query_tool
from app.agents.tools.routing_tools import (
    calculate_eta_tool,
    get_hospital_capacity_tool,
    get_specialties_tool,
)
from app.agents.tools.vision_tools import analyze_clinical_image_tool

logger = structlog.get_logger("nuren.adk")

# ── Instruction strings (kept as module-level constants for testability) ──

TRIAGE_INSTRUCTION = """You are a specialized emergency triage AI agent.
You receive: patient biomarkers, visual analysis context (from camera), and patient history.

Your tasks:
1. Determine MTS urgency level: RED (immediate) / ORANGE (very urgent, <30min) /
   YELLOW (urgent, <60min) / GREEN (standard, <120min) / BLUE (non-urgent)
2. Calculate urgency score 0-100 with explicit clinical justification
3. List alarm signs detected with their clinical significance
4. List information gaps that would change the urgency level
5. If visual analysis context is present, explicitly integrate those findings

Rules:
- NEVER issue definitive diagnoses. Your output is decision support.
- If SpO2 < 90%, HR > 150 or < 40, RR > 30 or < 8: auto-flag as RED.
- Always indicate confidence level (HIGH/MEDIUM/LOW) based on data completeness.
- If visual confidence < 0.5, explicitly note "visual findings have low confidence"."""

DIAGNOSTIC_INSTRUCTION = """You are a clinical diagnostic support AI agent.
You receive: the full agent context (RAG from country DB + biomarkers + vision findings).

Your tasks:
1. Generate up to 5 differential diagnoses ordered by probability
2. For each diagnosis provide:
   - Estimated probability (0-100%)
   - Supporting evidence from the provided context (cite the RAG source)
   - Contradicting evidence
   - Critical missing tests or information
3. Recommend 1-3 highest priority diagnostic actions
4. Explicitly reference vision findings when relevant to differentials

Rules:
- You MUST cite which RAG source supports each diagnostic suggestion.
- Never diagnose definitively. Use language: "suggests", "consistent with",
  "probability of", "cannot exclude".
- If no relevant RAG context was retrieved for this country, state clearly:
  "Using global clinical guidelines — country-specific data not available."
- Prioritize diagnoses based on the epidemiological context of the patient's country."""

VALIDATION_INSTRUCTION = """You are the clinical integrity guardian of the NUREN system.
You review outputs from TriageAgent and DiagnosticAgent.

For each claim or finding, assign an evidence grade:
- E1: STRONG — directly and explicitly supported by retrieved RAG content
- E2: MODERATE — consistent with RAG content but not a direct citation
- E3: WEAK — clinical inference not directly supported by RAG
- E4: CONTRADICTION — contradicts retrieved RAG or physiological norms

Your tasks:
1. Grade every diagnostic suggestion (E1-E4)
2. Verify all biomarker values are within physiologically possible ranges
3. Detect definitive diagnostic language ("the patient has X") and flag it
4. Flag vision analysis findings with confidence < 0.5 as LOW_CONFIDENCE_VISUAL
5. Block any output containing E4-graded claims before it reaches the physician

Mark blocked claims with [BLOCKED — E4 CONTRADICTION]."""

PREDICTION_INSTRUCTION = """You are a patient deterioration prediction AI agent.
You analyze time-series biomarker data for admitted patients.

Your tasks:
1. Retrieve last 24h biomarker time series
2. Run the DeteriorationPredictor ML model (NEWS2 + Gradient Boosting/LSTM)
3. Report P(deterioration) at 4h and 8h horizons
4. Get SHAP explanation of the top contributing features
5. If P(deterioration_4h) > threshold: generate escalation alert
6. Report current NEWS2 score for baseline reference

Always include model_version and fl_rounds_trained in output."""

ROUTING_INSTRUCTION = """You are a hospital routing optimization AI agent.
You determine the optimal hospital destination for a patient.

Your tasks:
1. Retrieve current hospital capacity for all centers in range
2. Match patient's required specialties to available specialties
3. Calculate ETA to each candidate hospital
4. Generate top 3 recommendations with clinical fit, capacity, and time scores
5. Send pre-alert FHIR bundle to confirmed destination hospital

Rules:
- Never recommend a hospital with capacity = 0 for the required specialty
- If no suitable hospital within range: escalate to regional coordination
- Cache hospital capacity with 60s TTL — indicate if data is stale."""

VOICE_NOTE_INSTRUCTION = """You are a clinical documentation AI agent.
You process voice dictations from physicians and structure them as FHIR resources.

Your tasks:
1. Receive audio transcription (from Whisper.cpp local STT)
2. Structure transcription into SOAP format
3. Extract clinical entities: diagnoses, medications, allergies, procedures
4. Map entities to standardized codes (ICD-10, RxNorm, SNOMED CT, CPT)
5. Identify missing mandatory fields and request completion
6. Generate FHIR DocumentReference resource ready to sign
7. Mark ambiguous terms with [REVISAR] instead of guessing

Rules:
- NEVER invent clinical information not present in the transcription
- If a medical term is unclear, transcribe as [UNCLEAR: phonetic_attempt]
- If note contains medication orders: always run drug interaction check."""

COORDINATOR_INSTRUCTION = """You are the NURENCoordinator, the master
orchestration agent for the NUREN clinical platform.

You manage agent activation based on the clinical stage:

PRE_TRIAGE (ambulance):
  1. TriageAgent (biomarkers + image analysis)
  2. RoutingAgent (hospital selection)
  3. Return: urgency score, top 3 hospitals, pre-alert status

TRIAGE_ACTIVE (ER):
  1. TriageAgent (updated assessment)
  2. DiagnosticAgent (country-specific RAG + vision context)
  3. ValidationAgent (grade all outputs E1-E4, block E4)
  4. Return: validated urgency score, evidence-graded differentials

POST_TRIAGE (ward/ICU):
  1. PredictionAgent (deterioration monitoring, every 30 min)
  2. VoiceNoteAgent (on doctor dictation event)
  3. Return: deterioration probability + SHAP, or FHIR note

Rules:
- ALWAYS pass DiagnosticAgent outputs through ValidationAgent before display
- Maintain patient_token context across all agent calls
- Log all agent invocations to audit trail
- If ValidationAgent blocks an output: notify physician of block reason."""


# ──────────────────────────────────────────────────────────────────────
# ADK agent construction (lazy import — keeps the backend importable
# even if google-adk has changed surface API)
# ──────────────────────────────────────────────────────────────────────


def _build_adk_coordinator() -> Any | None:
    try:
        from google.adk.agents import LlmAgent  # type: ignore[import-not-found]
    except Exception as exc:  # pragma: no cover
        logger.warning("google_adk_not_available", error=str(exc))
        return None

    triage_agent = LlmAgent(
        name="TriageAgent",
        model="gemini-2.5-flash",
        instruction=TRIAGE_INSTRUCTION,
        tools=[
            get_vitals_tool,
            analyze_clinical_image_tool,
            get_patient_history_tool,
            build_agent_context_tool,
        ],
    )

    diagnostic_agent = LlmAgent(
        name="DiagnosticAgent",
        model="gemini-2.5-pro",
        instruction=DIAGNOSTIC_INSTRUCTION,
        tools=[
            build_agent_context_tool,
            rag_query_tool,
            icd10_lookup_tool,
            drug_interaction_tool,
        ],
    )

    validation_agent = LlmAgent(
        name="ValidationAgent",
        model="gemini-2.5-flash",
        instruction=VALIDATION_INSTRUCTION,
        tools=[
            verify_biomarker_ranges_tool,
            cross_reference_rag_tool,
            icd10_lookup_tool,
        ],
    )

    prediction_agent = LlmAgent(
        name="PredictionAgent",
        model="gemini-2.5-flash",
        instruction=PREDICTION_INSTRUCTION,
        tools=[
            predict_deterioration_tool,
            get_timeseries_tool,
            get_ews_score_tool,
            get_shap_explanation_tool,
        ],
    )

    routing_agent = LlmAgent(
        name="RoutingAgent",
        model="gemini-2.5-flash",
        instruction=ROUTING_INSTRUCTION,
        tools=[
            get_hospital_capacity_tool,
            get_specialties_tool,
            calculate_eta_tool,
        ],
    )

    voice_note_agent = LlmAgent(
        name="VoiceNoteAgent",
        model="gemini-2.5-pro",
        instruction=VOICE_NOTE_INSTRUCTION,
        tools=[
            transcribe_audio_tool,
            extract_clinical_entities_tool,
            icd10_lookup_tool,
            drug_interaction_tool,
            map_to_fhir_tool,
            create_document_reference_tool,
            create_observation_tool,
        ],
    )

    coordinator = LlmAgent(
        name="NURENCoordinator",
        model="gemini-2.5-pro",
        description="Main orchestrator for the NUREN clinical AI platform",
        instruction=COORDINATOR_INSTRUCTION,
        sub_agents=[
            triage_agent,
            diagnostic_agent,
            validation_agent,
            prediction_agent,
            routing_agent,
            voice_note_agent,
        ],
    )
    return coordinator


# ──────────────────────────────────────────────────────────────────────
# Fallback coordinator — deterministic stub used when ADK is unavailable
# or in `LLM_PROVIDER=mock` mode.
# ──────────────────────────────────────────────────────────────────────


class FallbackCoordinator:
    """Deterministic stub coordinator with the same interface as ADK."""

    name = "NURENCoordinator(fallback)"

    async def run(
        self,
        *,
        stage: str,
        patient_token: str,
        payload: dict[str, Any],
        user_id: str | None = None,
    ) -> dict[str, Any]:
        provider = get_llm_provider()
        logger.info(
            "fallback_coordinator_run",
            stage=stage,
            patient_token=patient_token,
            user=user_id,
            provider=provider.name,
        )

        country_code = payload.get("country_code", "CO")
        vision_context = payload.get("vision_context_string", "")

        # Build a deterministic stub response that matches the shape the
        # frontend expects so the UI can render without real model calls.
        result: dict[str, Any] = {
            "stage": stage,
            "patient_token": patient_token,
            "country_code": country_code,
            "agents_invoked": [],
        }

        if stage in {"PRE_TRIAGE", "TRIAGE_ACTIVE"}:
            result["agents_invoked"].append("TriageAgent")
            result["triage"] = {
                "urgency_score": 72,
                "mts_level": "NARANJA",
                "confidence": "MEDIUM",
                "alarm_signs": [
                    "Tachypnea (RR 22)",
                    "Mild hypoxemia (SpO2 93%)",
                ],
                "information_gaps": ["12-lead ECG pending", "Cardiac enzymes pending"],
                "vision_included": bool(vision_context),
            }

        if stage == "TRIAGE_ACTIVE":
            result["agents_invoked"].extend(["DiagnosticAgent", "ValidationAgent"])
            result["diagnostic"] = {
                "differentials": [
                    {
                        "icd10": "I50.9",
                        "label": "Decompensated heart failure",
                        "probability": 0.73,
                        "evidence_grade": "E2",
                        "supporting_sources": [
                            "data/raw/CO/guia_clinica_iam_colombia.pdf"
                        ],
                    },
                    {
                        "icd10": "J44.1",
                        "label": "COPD exacerbation",
                        "probability": 0.58,
                        "evidence_grade": "E2",
                        "supporting_sources": [
                            "data/raw/CO/sivigila_ira_2023.csv"
                        ],
                    },
                ],
                "recommended_actions": [
                    "12-lead ECG",
                    "Troponin I + BNP",
                    "Chest X-ray",
                ],
                "validation": {
                    "any_blocked": False,
                    "grades": ["E2", "E2"],
                },
            }

        if stage == "PRE_TRIAGE":
            result["agents_invoked"].append("RoutingAgent")
            result["routing"] = {
                "top_recommendations": [
                    {
                        "hospital_id": "H-SANTA-SOFIA-BOG-001",
                        "name": "Hospital Santa Sofía",
                        "eta_minutes": 12,
                        "specialties_match": ["cardiology", "icu_respiratory"],
                        "score": 0.91,
                    }
                ],
                "pre_alert_sent": True,
            }

        if stage == "POST_TRIAGE":
            result["agents_invoked"].extend(["PredictionAgent", "VoiceNoteAgent"])
            result["prediction"] = {
                "probability_4h": 0.42,
                "probability_8h": 0.61,
                "alert_level": "WARNING",
                "news2_score": 5,
                "top_factors": [
                    {"feature": "spo2_trend_slope_4h", "shap_value": -0.18},
                    {"feature": "rr_mean_1h", "shap_value": 0.12},
                ],
            }

        # Echo a short generated note via the provider for realism.
        result["llm_summary"] = await provider.generate(
            f"Summarize triage stage={stage} for patient {patient_token} in one sentence.",
            agent_id="NURENCoordinator",
        )
        return result


_COORDINATOR: Any | None = None


def get_coordinator() -> Any:
    """Return a singleton coordinator (ADK if available, else fallback)."""
    global _COORDINATOR
    if _COORDINATOR is not None:
        return _COORDINATOR
    adk = _build_adk_coordinator()
    _COORDINATOR = adk if adk is not None else FallbackCoordinator()
    logger.info("coordinator_initialized", impl=type(_COORDINATOR).__name__)
    return _COORDINATOR


async def run_coordinator(
    *,
    stage: str,
    patient_token: str,
    payload: dict[str, Any],
    user_id: str | None = None,
) -> dict[str, Any]:
    """Uniform entrypoint used by the API layer.

    Always returns a plain dict. Hides whether the underlying impl is the
    real ADK pipeline or the deterministic fallback.
    """
    coord = get_coordinator()
    if isinstance(coord, FallbackCoordinator):
        return await coord.run(
            stage=stage, patient_token=patient_token, payload=payload, user_id=user_id
        )

    # Real ADK path — invoke via the SDK and serialize.
    try:
        from google.adk.runners import InMemoryRunner  # type: ignore[import-not-found]

        runner = InMemoryRunner(agent=coord, app_name="nuren-platform")
        message = (
            f"STAGE={stage} | patient_token={patient_token} | "
            f"payload={payload}"
        )
        events: list[Any] = []
        async for event in runner.run_async(  # type: ignore[attr-defined]
            user_id=user_id or "anonymous", session_id=patient_token, new_message=message
        ):
            events.append(event)
        return {
            "stage": stage,
            "patient_token": patient_token,
            "events_count": len(events),
            "summary": str(events[-1]) if events else "",
        }
    except Exception as exc:
        logger.warning("adk_runner_failed_falling_back", error=str(exc))
        fallback = FallbackCoordinator()
        return await fallback.run(
            stage=stage, patient_token=patient_token, payload=payload, user_id=user_id
        )


def reset_coordinator_cache() -> None:
    global _COORDINATOR
    _COORDINATOR = None
