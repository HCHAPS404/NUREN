"""Scenario: Andrés Vargas — Doctor (full triage + voice notes + deterioration).

Steps:
  1. Receive AI suggestion (DiagnosticAgent + ValidationAgent grades)
  2. Predict deterioration for an admitted patient
  3. Dictate voice note → SOAP → FHIR DocumentReference
  4. Verify FHIR resources are well-formed
"""

from __future__ import annotations

import pytest

from app.agents.coordinator import reset_coordinator_cache, run_coordinator
from app.agents.llm_provider import reset_provider_cache
from app.agents.tools.ml_tools import predict_deterioration
from app.fhir.resources import create_triage_encounter, create_vital_signs_observation


@pytest.fixture(autouse=True)
def reset_singletons() -> None:
    reset_provider_cache()
    reset_coordinator_cache()


@pytest.mark.asyncio
async def test_active_triage_returns_differentials() -> None:
    result = await run_coordinator(
        stage="TRIAGE_ACTIVE",
        patient_token="33333333-3333-3333-3333-333333333333",
        payload={
            "country_code": "CO",
            "vitals": {"spo2": 93, "heart_rate": 104, "respiratory_rate": 22, "temperature": 37.4},
        },
        user_id="doctor-andres",
    )
    assert result["stage"] == "TRIAGE_ACTIVE"
    assert "ValidationAgent" in result["agents_invoked"]
    diffs = result["diagnostic"]["differentials"]
    assert len(diffs) >= 1
    for d in diffs:
        assert d["evidence_grade"] in {"E1", "E2", "E3", "E4"}


def test_deterioration_predict_returns_valid_payload() -> None:
    pred = predict_deterioration("33333333-3333-3333-3333-333333333333", hours_since_admission=12, icu_flag=False)
    assert 0.0 <= pred["probability_4h"] <= 1.0
    assert 0.0 <= pred["probability_8h"] <= 1.0
    assert pred["alert_level"] in {"NORMAL", "WARNING", "CRITICAL"}
    assert pred["news2_score"] >= 0


def test_fhir_resources_are_well_formed() -> None:
    enc = create_triage_encounter(
        "33333333-3333-3333-3333-333333333333",
        {"urgency_score": 72, "mts_level": "NARANJA", "country_code": "CO"},
    )
    assert enc["resourceType"] == "Encounter"
    assert enc["class"]["code"] == "EMER"
    obs = create_vital_signs_observation(
        "33333333-3333-3333-3333-333333333333",
        {"spo2": 93, "heart_rate": 104, "respiratory_rate": 22, "temperature": 37.4, "systolic_bp": 130, "diastolic_bp": 82},
    )
    assert obs["resourceType"] == "Observation"
    assert any(c["code"]["coding"][0]["code"] == "59408-5" for c in obs["component"])
