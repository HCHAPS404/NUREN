"""Hospital capacity and routing tools (stub data)."""

from __future__ import annotations

import math
from typing import Any

# In a real deployment this is fed by the hospital_directory table +
# realtime feeds from each hospital's bed-management system.
_HOSPITAL_CACHE: list[dict[str, Any]] = [
    {
        "hospital_id": "H-SANTA-SOFIA-BOG-001",
        "name": "Hospital Santa Sofía",
        "city": "Bogotá",
        "lat": 4.6533,
        "lng": -74.0836,
        "specialties": ["cardiology", "pulmonology", "icu_respiratory", "emergency"],
        "bed_count_total": 220,
        "bed_count_available": 12,
        "icu_count_available": 3,
        "country_code": "CO",
    },
    {
        "hospital_id": "H-CENTRAL-BOG-002",
        "name": "Hospital Central Bogotá",
        "city": "Bogotá",
        "lat": 4.6097,
        "lng": -74.0817,
        "specialties": ["trauma", "neurosurgery", "icu_general", "emergency"],
        "bed_count_total": 350,
        "bed_count_available": 24,
        "icu_count_available": 5,
        "country_code": "CO",
    },
    {
        "hospital_id": "H-NORTE-BOG-003",
        "name": "Hospital Norte",
        "city": "Bogotá",
        "lat": 4.7110,
        "lng": -74.0721,
        "specialties": ["pediatrics", "internal_medicine", "emergency"],
        "bed_count_total": 180,
        "bed_count_available": 6,
        "icu_count_available": 1,
        "country_code": "CO",
    },
]


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def get_hospital_capacity(country_code: str = "CO") -> list[dict[str, Any]]:
    return [h for h in _HOSPITAL_CACHE if h["country_code"] == country_code]


def get_specialties(hospital_id: str) -> list[str]:
    for h in _HOSPITAL_CACHE:
        if h["hospital_id"] == hospital_id:
            return list(h["specialties"])
    return []


def calculate_eta(
    origin_lat: float, origin_lng: float, hospital_id: str, avg_speed_kmh: float = 45.0
) -> dict[str, Any]:
    for h in _HOSPITAL_CACHE:
        if h["hospital_id"] == hospital_id:
            distance = _haversine_km(origin_lat, origin_lng, h["lat"], h["lng"])
            eta_minutes = int((distance / avg_speed_kmh) * 60)
            return {
                "hospital_id": hospital_id,
                "distance_km": round(distance, 2),
                "eta_minutes": eta_minutes,
                "avg_speed_kmh": avg_speed_kmh,
            }
    return {"error": "hospital_not_found", "hospital_id": hospital_id}


# ── ADK tool registration ──────────────────────────────────────────
try:
    from google.adk.tools import FunctionTool  # type: ignore[import-not-found]

    get_hospital_capacity_tool = FunctionTool(func=get_hospital_capacity)
    get_specialties_tool = FunctionTool(func=get_specialties)
    calculate_eta_tool = FunctionTool(func=calculate_eta)
except ImportError:  # pragma: no cover

    class _StubTool:
        def __init__(self, func):
            self.func = func

        def __call__(self, *args, **kwargs):
            return self.func(*args, **kwargs)

    get_hospital_capacity_tool = _StubTool(get_hospital_capacity)
    get_specialties_tool = _StubTool(get_specialties)
    calculate_eta_tool = _StubTool(calculate_eta)
