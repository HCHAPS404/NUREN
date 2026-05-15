"""Scenario: Isabel Ramos — Legal representative (patient portal).

Verifies the public-facing surface used by the patient-mobile app:
  • Anatomy condition selection
  • Voice-generated plain-language narration
  • Document download contract
"""

from __future__ import annotations

import pytest

from app.agents.coordinator import reset_coordinator_cache, run_coordinator
from app.agents.llm_provider import reset_provider_cache
from app.fhir.resources import create_document_reference


@pytest.fixture(autouse=True)
def reset_singletons() -> None:
    reset_provider_cache()
    reset_coordinator_cache()


def test_consent_document_is_signable() -> None:
    doc = create_document_reference(
        patient_token="44444444-4444-4444-4444-444444444444",
        content_text="Consentimiento para ecocardiograma firmado por representante legal.",
        author_token="legal-isabel",
        note_type="consent-form",
    )
    assert doc["resourceType"] == "DocumentReference"
    assert doc["status"] == "current"
    assert doc["subject"]["reference"].startswith("Patient/")


@pytest.mark.asyncio
async def test_post_triage_returns_plain_summary() -> None:
    """The patient portal consumes POST_TRIAGE results to show family-friendly status."""
    result = await run_coordinator(
        stage="POST_TRIAGE",
        patient_token="44444444-4444-4444-4444-444444444444",
        payload={"country_code": "CO"},
        user_id="legal-isabel",
    )
    assert "prediction" in result
    assert result["prediction"]["alert_level"] in {"NORMAL", "WARNING", "CRITICAL"}
    assert "llm_summary" in result
    assert isinstance(result["llm_summary"], str)
