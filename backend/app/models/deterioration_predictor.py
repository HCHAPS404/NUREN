"""Deterioration prediction model.

Two ML heads are trained on the same feature vector:
  • 4h horizon (P(deterioration in next 4 hours))
  • 8h horizon

Baseline: NEWS2 score. SHAP TreeExplainer provides explainability. The
production model is fine-tuned per hospital via Federated Learning
(see `app/ml/federated_trainer.py`).

If the .pkl artifacts are missing (skeleton bring-up), a degenerate
constant-probability fallback is used so the pipeline keeps running and
returns deterministic, safe-to-display numbers.
"""

from __future__ import annotations

import logging
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class DeteriorationPrediction:
    probability_4h: float
    probability_8h: float
    alert_level: str  # NORMAL / WARNING / CRITICAL
    news2_score: int
    contributing_factors: list[dict[str, Any]]
    recommended_actions: list[str]
    model_version: str
    fl_rounds_trained: int
    confidence_note: str | None = None
    extras: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


FEATURES = [
    "spo2_mean_1h",
    "spo2_min_1h",
    "spo2_trend_slope_4h",
    "hr_mean_1h",
    "hr_max_1h",
    "hr_hrv_rmssd",
    "rr_mean_1h",
    "rr_trend_slope_2h",
    "temp_current",
    "temp_delta_4h",
    "sbp_mean_1h",
    "dbp_mean_1h",
    "map_trend_slope_4h",
    "gcs_total",
    "news2_score_current",
    "age_normalized",
    "comorbidity_index",
    "hours_since_admission",
    "icu_flag",
]


class DeteriorationPredictor:
    def __init__(self) -> None:
        self.warning = settings.DETERIORATION_WARNING_THRESHOLD
        self.critical = settings.DETERIORATION_CRITICAL_THRESHOLD
        self.model_version = settings.DETERIORATION_MODEL_VERSION
        self.fl_rounds_trained = 0
        self._model_4h = None
        self._model_8h = None
        self._scaler = None
        self._explainer = None
        self._last_shap: dict[str, Any] = {}
        self._load_artifacts()

    def _load_artifacts(self) -> None:
        base = Path(settings.DETERIORATION_MODEL_PATH)
        try:
            import joblib

            p4 = base / f"gb_4h_v{self.model_version}.pkl"
            p8 = base / f"gb_8h_v{self.model_version}.pkl"
            ps = base / f"scaler_v{self.model_version}.pkl"
            if p4.exists() and p8.exists() and ps.exists():
                self._model_4h = joblib.load(p4)
                self._model_8h = joblib.load(p8)
                self._scaler = joblib.load(ps)
                try:
                    import shap

                    self._explainer = shap.TreeExplainer(self._model_4h)
                except Exception as exc:
                    logger.warning("shap_unavailable: %s", exc)
                logger.info("deterioration_models_loaded version=%s", self.model_version)
            else:
                logger.warning("deterioration_artifacts_missing — falling back to NEWS2-only mode")
        except Exception as exc:
            logger.warning("deterioration_load_failed: %s", exc)

    # ── Feature extraction from a biomarker series ──────────────────
    @staticmethod
    def _series_for(series: list[dict[str, Any]], metric: str) -> list[float]:
        return [float(r["value"]) for r in series if r.get("metric") == metric]

    @classmethod
    def extract_features(
        cls, series: list[dict[str, Any]], ctx: dict[str, Any]
    ) -> dict[str, float]:
        def mean_last_n(xs: list[float], n: int = 12) -> float:
            xs = xs[-n:]
            return sum(xs) / len(xs) if xs else 0.0

        def slope(xs: list[float]) -> float:
            if len(xs) < 2:
                return 0.0
            n = len(xs)
            mean_x = (n - 1) / 2
            mean_y = sum(xs) / n
            num = sum((i - mean_x) * (v - mean_y) for i, v in enumerate(xs))
            den = sum((i - mean_x) ** 2 for i in range(n))
            return num / den if den else 0.0

        spo2 = cls._series_for(series, "spo2")
        hr = cls._series_for(series, "heart_rate")
        rr = cls._series_for(series, "respiratory_rate")
        temp = cls._series_for(series, "temperature")
        sbp = cls._series_for(series, "systolic_bp")
        dbp = cls._series_for(series, "diastolic_bp")

        return {
            "spo2_mean_1h": mean_last_n(spo2),
            "spo2_min_1h": min(spo2) if spo2 else 95.0,
            "spo2_trend_slope_4h": slope(spo2),
            "hr_mean_1h": mean_last_n(hr),
            "hr_max_1h": max(hr) if hr else 90.0,
            "hr_hrv_rmssd": _rmssd(hr),
            "rr_mean_1h": mean_last_n(rr),
            "rr_trend_slope_2h": slope(rr[-24:] if rr else []),
            "temp_current": temp[-1] if temp else 36.5,
            "temp_delta_4h": (temp[-1] - temp[0]) if len(temp) > 1 else 0.0,
            "sbp_mean_1h": mean_last_n(sbp),
            "dbp_mean_1h": mean_last_n(dbp),
            "map_trend_slope_4h": slope(sbp),
            "gcs_total": float(ctx.get("gcs", 15)),
            "news2_score_current": float(cls.compute_news2_static(spo2, hr, rr, temp, sbp)),
            "age_normalized": float(ctx.get("age", 50)) / 100.0,
            "comorbidity_index": float(ctx.get("comorbidity_index", 0)) / 10.0,
            "hours_since_admission": float(ctx.get("hours_since_admission", 0)),
            "icu_flag": float(ctx.get("icu_flag", 0)),
        }

    @staticmethod
    def compute_news2_static(spo2, hr, rr, temp, sbp) -> int:  # noqa: ANN001
        score = 0
        s = spo2[-1] if spo2 else 97
        if s <= 91:
            score += 3
        elif s <= 93:
            score += 2
        elif s <= 95:
            score += 1
        h = hr[-1] if hr else 80
        if h <= 40 or h > 130:
            score += 3
        elif h <= 50 or h > 110:
            score += 1
        elif h > 90:
            score += 1
        r = rr[-1] if rr else 16
        if r <= 8 or r > 25:
            score += 3
        elif r > 20:
            score += 2
        elif r <= 11:
            score += 1
        return score

    # ── Inference ────────────────────────────────────────────────────
    def predict(
        self, series: list[dict[str, Any]], ctx: dict[str, Any]
    ) -> DeteriorationPrediction:
        features = self.extract_features(series, ctx)
        feature_vec = [features[f] for f in FEATURES]

        if self._model_4h is not None and self._scaler is not None:
            import numpy as np

            scaled = self._scaler.transform([feature_vec])
            prob_4h = float(self._model_4h.predict_proba(scaled)[0][1])
            prob_8h = float(self._model_8h.predict_proba(scaled)[0][1])
            shap_pairs = self._shap_pairs(scaled, features)
        else:
            # NEWS2-driven heuristic: maps score 0-12 → 0-0.9 probability
            n2 = features["news2_score_current"]
            prob_4h = min(0.9, max(0.05, n2 / 12.0))
            prob_8h = min(0.95, prob_4h + 0.15)
            shap_pairs = [
                {"feature": "news2_score_current", "shap_value": prob_4h - 0.3, "feature_value": n2},
            ]

        alert = "NORMAL"
        if prob_4h >= self.critical:
            alert = "CRITICAL"
        elif prob_4h >= self.warning:
            alert = "WARNING"

        recommendations = self._recommend(prob_4h, shap_pairs)

        prediction = DeteriorationPrediction(
            probability_4h=round(prob_4h, 3),
            probability_8h=round(prob_8h, 3),
            alert_level=alert,
            news2_score=int(features["news2_score_current"]),
            contributing_factors=shap_pairs,
            recommended_actions=recommendations,
            model_version=self.model_version,
            fl_rounds_trained=self.fl_rounds_trained,
            confidence_note=(
                None
                if self._model_4h is not None
                else "Heuristic NEWS2 mode — placeholder model artifacts missing."
            ),
            extras={"features": features},
        )
        self._last_shap[ctx.get("patient_token", "anon")] = {
            "shap_pairs": shap_pairs,
            "features": features,
        }
        return prediction

    def predict_for_token(
        self,
        patient_token: str,
        hours_since_admission: int = 0,
        icu_flag: bool = False,
    ) -> dict[str, Any]:
        from app.agents.tools.biomarker_tools import get_timeseries

        series = get_timeseries(patient_token, hours=24)
        ctx = {
            "patient_token": patient_token,
            "age": 65,
            "comorbidity_index": 2,
            "hours_since_admission": hours_since_admission,
            "icu_flag": int(icu_flag),
            "gcs": 15,
        }
        return self.predict(series, ctx).to_dict()

    def last_shap_explanation(self, patient_token: str) -> dict[str, Any]:
        return self._last_shap.get(patient_token, {})

    def _shap_pairs(self, scaled, features: dict[str, float]) -> list[dict[str, Any]]:
        if self._explainer is None:
            return []
        try:
            vals = self._explainer.shap_values(scaled)
            arr = vals[1][0] if isinstance(vals, list) else vals[0]
            pairs = sorted(
                zip(FEATURES, [float(x) for x in arr]), key=lambda p: abs(p[1]), reverse=True
            )[:5]
            return [
                {"feature": f, "shap_value": round(s, 4), "feature_value": features[f]}
                for f, s in pairs
            ]
        except Exception as exc:
            logger.warning("shap_explain_failed: %s", exc)
            return []

    @staticmethod
    def _recommend(prob: float, factors: list[dict[str, Any]]) -> list[str]:
        actions: list[str] = []
        top = [f["feature"] for f in factors[:3]]
        if prob >= 0.7:
            actions.append("Immediate physician assessment required.")
        if "spo2_trend_slope_4h" in top:
            actions.append("Reassess oxygenation — consider supplemental O2 or ABG.")
        if "map_trend_slope_4h" in top:
            actions.append("Monitor blood pressure q15min — assess fluid status.")
        if "hr_hrv_rmssd" in top:
            actions.append("12-lead ECG — assess for arrhythmia.")
        if not actions:
            actions.append("Continue current monitoring protocol.")
        return actions


def _rmssd(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    diffs = [(values[i] - values[i - 1]) ** 2 for i in range(1, len(values))]
    return math.sqrt(sum(diffs) / len(diffs))


_PREDICTOR: DeteriorationPredictor | None = None


def get_predictor() -> DeteriorationPredictor:
    global _PREDICTOR
    if _PREDICTOR is None:
        _PREDICTOR = DeteriorationPredictor()
    return _PREDICTOR
