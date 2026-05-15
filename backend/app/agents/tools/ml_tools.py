"""ADK tools wrapping the DeteriorationPredictor."""

from __future__ import annotations

from typing import Any

from app.models.deterioration_predictor import get_predictor


def predict_deterioration(
    patient_token: str,
    hours_since_admission: int = 0,
    icu_flag: bool = False,
) -> dict[str, Any]:
    """Run the deterioration ML model on the latest 24h of biomarkers."""
    predictor = get_predictor()
    result = predictor.predict_for_token(
        patient_token=patient_token,
        hours_since_admission=hours_since_admission,
        icu_flag=icu_flag,
    )
    return result


def get_shap_explanation(patient_token: str) -> dict[str, Any]:
    predictor = get_predictor()
    return predictor.last_shap_explanation(patient_token)


# ── ADK tool registration ──────────────────────────────────────────
try:
    from google.adk.tools import FunctionTool  # type: ignore[import-not-found]

    predict_deterioration_tool = FunctionTool(func=predict_deterioration)
    get_shap_explanation_tool = FunctionTool(func=get_shap_explanation)
except ImportError:  # pragma: no cover

    class _StubTool:
        def __init__(self, func):
            self.func = func

        def __call__(self, *args, **kwargs):
            return self.func(*args, **kwargs)

    predict_deterioration_tool = _StubTool(predict_deterioration)
    get_shap_explanation_tool = _StubTool(get_shap_explanation)
