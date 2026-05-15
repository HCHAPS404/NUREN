"""Vision pipeline contract tests."""

from __future__ import annotations

from app.vision.schemas import (
    ClinicalVisionResult,
    FacialExpressionIndicators,
    PainLevel,
)


def test_clinical_vision_result_serializes_to_natural_language() -> None:
    result = ClinicalVisionResult(
        analysis_timestamp="2026-05-15T17:30:00Z",
        analysis_mode="cloud_full",
        image_type="facial",
        facial_expression=FacialExpressionIndicators(
            pain_level=PainLevel.MODERATE,
            cpot_estimated_score=4,
            brow_furrowing=True,
            eye_tightening=True,
            lip_tightening=False,
            nose_wrinkling=False,
            grimacing=True,
            confidence=0.81,
            model_attention_region="eyebrows",
        ),
        overall_clinical_concern="moderate",
        key_findings=["CPOT 4/8 with brow furrowing"],
        recommended_immediate_action=None,
        analysis_limitations=[],
        validation_status="validated",
    )
    text = result.to_rag_context_string()
    assert "[VISUAL ANALYSIS — FACIAL" in text
    assert "CPOT score=4/8" in text
    assert "brow_furrowing=True" in text


def test_cpot_score_outside_range_is_rejected() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        FacialExpressionIndicators(
            pain_level=PainLevel.SEVERE,
            cpot_estimated_score=99,  # invalid
            brow_furrowing=True,
            eye_tightening=True,
            lip_tightening=False,
            nose_wrinkling=False,
            grimacing=True,
            confidence=0.9,
            model_attention_region="full_face",
        )
