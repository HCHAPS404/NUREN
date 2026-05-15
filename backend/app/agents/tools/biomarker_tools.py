"""Biomarker query tools backed by TimescaleDB (stub data for now)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

# ── Synthetic biomarker generator for the skeleton ─────────────────


def _synthetic_series(patient_token: str, hours: int = 2) -> list[dict[str, Any]]:
    """Return a deterministic synthetic 2-hour biomarker series."""
    now = datetime.now(timezone.utc)
    seed = abs(hash(patient_token)) % 1000
    rows: list[dict[str, Any]] = []
    base = {"spo2": 96, "heart_rate": 82, "respiratory_rate": 16, "temperature": 36.8, "systolic_bp": 120, "diastolic_bp": 78}
    for i in range(hours * 12):  # 5-minute resolution
        offset = (seed + i) % 7 - 3
        t = (now - timedelta(minutes=5 * i)).isoformat()
        for metric, value in base.items():
            rows.append({"time": t, "metric": metric, "value": value + offset * 0.3, "unit": "varies"})
    return rows


def get_vitals(patient_token: str) -> dict[str, Any]:
    """Return the most recent vital signs for a patient (stub)."""
    series = _synthetic_series(patient_token, hours=1)
    latest: dict[str, float] = {}
    for row in series:
        if row["metric"] not in latest:
            latest[row["metric"]] = float(row["value"])
    return {
        "patient_token": patient_token,
        "timestamp": series[0]["time"] if series else None,
        **latest,
    }


def get_timeseries(patient_token: str, hours: int = 24) -> list[dict[str, Any]]:
    return _synthetic_series(patient_token, hours=hours)


def get_ews_score(patient_token: str) -> dict[str, Any]:
    """Compute a simple NEWS2 score from the latest vitals (stub)."""
    v = get_vitals(patient_token)
    score = 0
    if v.get("spo2", 100) <= 91:
        score += 3
    elif v.get("spo2", 100) <= 93:
        score += 2
    elif v.get("spo2", 100) <= 95:
        score += 1
    hr = v.get("heart_rate", 80)
    if hr <= 40 or hr > 130:
        score += 3
    elif hr > 110 or hr <= 50:
        score += 1
    rr = v.get("respiratory_rate", 16)
    if rr <= 8 or rr > 25:
        score += 3
    elif rr > 20:
        score += 2
    return {
        "patient_token": patient_token,
        "news2_score": score,
        "computed_at": v.get("timestamp"),
        "alert_level": "CRITICAL" if score >= 7 else "WARNING" if score >= 5 else "NORMAL",
    }


# ── ADK tool registration ──────────────────────────────────────────
try:
    from google.adk.tools import FunctionTool  # type: ignore[import-not-found]

    get_vitals_tool = FunctionTool(func=get_vitals)
    get_timeseries_tool = FunctionTool(func=get_timeseries)
    get_ews_score_tool = FunctionTool(func=get_ews_score)
except ImportError:  # pragma: no cover

    class _StubTool:
        def __init__(self, func):
            self.func = func

        def __call__(self, *args, **kwargs):
            return self.func(*args, **kwargs)

    get_vitals_tool = _StubTool(get_vitals)
    get_timeseries_tool = _StubTool(get_timeseries)
    get_ews_score_tool = _StubTool(get_ews_score)
