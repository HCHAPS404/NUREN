"""Scenario: Carlos Mendoza — Paramedic (ambulance, edge AI → cloud sync).

Steps:
  1. Capture biomarkers offline (edge engine scores urgency)
  2. Restore connectivity → coordinator runs PRE_TRIAGE
  3. Routing recommendation returns top 3 hospitals
  4. Pre-alert FHIR bundle generated
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.agents.coordinator import reset_coordinator_cache
from app.agents.llm_provider import reset_provider_cache
from app.edge_facade import get_edge_engine


@pytest.fixture(autouse=True)
def reset_singletons() -> None:
    reset_provider_cache()
    reset_coordinator_cache()


def test_edge_engine_scores_urgency_offline() -> None:
    engine = get_edge_engine()
    result = engine.score_urgency(
        {"spo2": 88, "heart_rate": 118, "respiratory_rate": 22, "temperature": 38.5, "systolic_bp": 110}
    )
    assert result.mode in {"OFFLINE_EDGE_ONNX", "OFFLINE_HEURISTIC"}
    assert 0 <= result.urgency_score <= 100
    assert result.mts_level in {"ROJO", "NARANJA", "AMARILLO", "VERDE", "AZUL"}


def test_routing_returns_at_least_one_hospital(client: TestClient) -> None:
    r = client.get("/api/v1/ambulance/routing?country_code=CO&lat=4.65&lng=-74.08")
    assert r.status_code == 200
    body = r.json()
    assert "hospitals" in body
    assert len(body["hospitals"]) >= 1
    for h in body["hospitals"]:
        assert "eta_minutes" in h


def test_agents_list_includes_six_subagents(client: TestClient) -> None:
    r = client.get("/api/v1/agents/list")
    assert r.status_code == 200
    body = r.json()
    names = [a["name"] for a in body["agents"]]
    expected = {"TriageAgent", "DiagnosticAgent", "ValidationAgent", "PredictionAgent", "RoutingAgent", "VoiceNoteAgent"}
    assert expected.issubset(set(names))


@pytest.mark.asyncio
async def test_coordinator_pre_triage_stage() -> None:
    from app.agents.coordinator import run_coordinator

    result = await run_coordinator(
        stage="PRE_TRIAGE",
        patient_token="11111111-1111-1111-1111-111111111111",
        payload={
            "vitals": {"spo2": 88, "heart_rate": 118, "respiratory_rate": 22, "temperature": 38.5},
            "country_code": "CO",
        },
        user_id="paramedic-carlos",
    )
    assert result["stage"] == "PRE_TRIAGE"
    assert "TriageAgent" in result["agents_invoked"]
    assert "RoutingAgent" in result["agents_invoked"]
    assert "routing" in result
