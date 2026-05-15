"""Offline AI engine for ambulance devices.

Models (~50MB total, INT8-quantized ONNX):
  • urgency_scorer_int8.onnx    — tabular features → urgency score
  • trauma_classifier_int8.onnx — MobileNetV3 → 5-class trauma severity

The hospital cache (SQLite) holds the last sync of hospital_directory
so the paramedic can see destinations even without network.

If ONNX artifacts are missing (skeleton bring-up), this engine falls
back to a deterministic NEWS2-style heuristic so the paramedic UI
keeps working — the result is clearly labelled `mode=OFFLINE_HEURISTIC`.
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class EdgeTriageResult:
    urgency_score: float
    mts_level: str
    trauma_class: str | None
    confidence: float
    mode: str
    sync_pending: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


MTS_LADDER = ["AZUL", "VERDE", "AMARILLO", "NARANJA", "ROJO"]


class EdgeTriageEngine:
    def __init__(self, models_dir: str | Path = "edge/models", cache_db: str | Path = "edge/hospital_cache.db") -> None:
        self.models_dir = Path(models_dir)
        self.urgency_session = None
        self.trauma_session = None
        self._load_models()
        self.cache_db_path = Path(cache_db)
        self._ensure_cache_schema()

    def _load_models(self) -> None:
        try:
            import onnxruntime as ort
        except ImportError:
            logger.warning("onnxruntime_unavailable — edge engine in heuristic mode")
            return
        urgency = self.models_dir / "urgency_scorer_int8.onnx"
        trauma = self.models_dir / "trauma_classifier_int8.onnx"
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        if urgency.exists() and urgency.stat().st_size > 0:
            try:
                self.urgency_session = ort.InferenceSession(str(urgency), sess_options=opts, providers=["CPUExecutionProvider"])
            except Exception as exc:
                logger.warning("urgency_model_load_failed: %s", exc)
        if trauma.exists() and trauma.stat().st_size > 0:
            try:
                self.trauma_session = ort.InferenceSession(str(trauma), sess_options=opts, providers=["CPUExecutionProvider"])
            except Exception as exc:
                logger.warning("trauma_model_load_failed: %s", exc)

    def _ensure_cache_schema(self) -> None:
        self.cache_db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.cache_db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS hospitals (
                    hospital_id TEXT PRIMARY KEY,
                    name        TEXT,
                    lat         REAL,
                    lng         REAL,
                    specialties TEXT,
                    bed_count   INTEGER,
                    updated_at  TEXT
                )
                """
            )

    # ── Triage scoring ──────────────────────────────────────────────
    def score_urgency(self, vitals: dict[str, Any]) -> EdgeTriageResult:
        if self.urgency_session is not None:
            import numpy as np

            features = np.array(
                [
                    [
                        float(vitals.get("spo2", 98)),
                        float(vitals.get("heart_rate", 80)),
                        float(vitals.get("respiratory_rate", 16)),
                        float(vitals.get("temperature", 36.5)),
                        float(vitals.get("systolic_bp", 120)),
                        float(vitals.get("age", 40)),
                        float(vitals.get("gcs", 15)),
                    ]
                ],
                dtype=np.float32,
            )
            out = self.urgency_session.run(None, {"input": features})
            score = float(out[0][0])
            return EdgeTriageResult(
                urgency_score=round(score * 100, 1),
                mts_level=self._score_to_mts(score),
                trauma_class=None,
                confidence=0.85,
                mode="OFFLINE_EDGE_ONNX",
                sync_pending=True,
            )

        # Heuristic fallback when ONNX model is unavailable.
        score = self._heuristic_score(vitals)
        return EdgeTriageResult(
            urgency_score=round(score * 100, 1),
            mts_level=self._score_to_mts(score),
            trauma_class=None,
            confidence=0.62,
            mode="OFFLINE_HEURISTIC",
            sync_pending=True,
        )

    def classify_trauma_image(self, image_bytes: bytes) -> EdgeTriageResult:
        if self.trauma_session is None:
            return EdgeTriageResult(
                urgency_score=50.0, mts_level="AMARILLO", trauma_class="moderate_trauma",
                confidence=0.50, mode="OFFLINE_HEURISTIC", sync_pending=True,
            )
        try:
            import cv2  # type: ignore[import-not-found]
            import numpy as np
        except ImportError:
            logger.warning("opencv_unavailable for trauma classifier")
            return EdgeTriageResult(
                urgency_score=50.0, mts_level="AMARILLO", trauma_class="moderate_trauma",
                confidence=0.40, mode="OFFLINE_HEURISTIC", sync_pending=True,
            )
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        img = cv2.resize(img, (224, 224)).astype(np.float32) / 255.0
        img = np.expand_dims(img, axis=0)
        out = self.trauma_session.run(None, {"input": img})
        probs = out[0][0]
        idx = int(np.argmax(probs))
        classes = ["no_trauma", "minor_trauma", "moderate_trauma", "severe_trauma", "critical_trauma"]
        return EdgeTriageResult(
            urgency_score=float(idx) * 25.0,
            mts_level=self._idx_to_mts(idx),
            trauma_class=classes[idx],
            confidence=float(np.max(probs)),
            mode="OFFLINE_EDGE_ONNX",
            sync_pending=True,
        )

    # ── Hospital cache ──────────────────────────────────────────────
    def get_cached_hospitals(self) -> list[dict[str, Any]]:
        with sqlite3.connect(self.cache_db_path) as conn:
            rows = conn.execute(
                "SELECT hospital_id, name, lat, lng, specialties, bed_count, updated_at FROM hospitals"
            ).fetchall()
        return [
            {
                "hospital_id": r[0], "name": r[1], "lat": r[2], "lng": r[3],
                "specialties": (r[4] or "").split(","), "bed_count": r[5], "data_freshness": r[6],
            }
            for r in rows
        ]

    def upsert_hospital_cache(self, hospitals: list[dict[str, Any]]) -> int:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.cache_db_path) as conn:
            for h in hospitals:
                conn.execute(
                    """
                    INSERT INTO hospitals (hospital_id, name, lat, lng, specialties, bed_count, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(hospital_id) DO UPDATE SET
                      name=excluded.name, lat=excluded.lat, lng=excluded.lng,
                      specialties=excluded.specialties, bed_count=excluded.bed_count,
                      updated_at=excluded.updated_at
                    """,
                    (
                        h["hospital_id"], h["name"], h.get("lat", 0.0), h.get("lng", 0.0),
                        ",".join(h.get("specialties", [])), h.get("bed_count_available", 0), now,
                    ),
                )
            conn.commit()
        return len(hospitals)

    # ── Helpers ─────────────────────────────────────────────────────
    @staticmethod
    def _heuristic_score(v: dict[str, Any]) -> float:
        score = 0.2
        if float(v.get("spo2", 98)) < 92:
            score += 0.3
        if float(v.get("heart_rate", 80)) > 130 or float(v.get("heart_rate", 80)) < 50:
            score += 0.2
        if float(v.get("respiratory_rate", 16)) > 24 or float(v.get("respiratory_rate", 16)) < 10:
            score += 0.2
        if float(v.get("temperature", 36.5)) > 38.5:
            score += 0.1
        return min(0.99, score)

    @staticmethod
    def _score_to_mts(score: float) -> str:
        if score > 0.85:
            return "ROJO"
        if score > 0.65:
            return "NARANJA"
        if score > 0.40:
            return "AMARILLO"
        if score > 0.20:
            return "VERDE"
        return "AZUL"

    @staticmethod
    def _idx_to_mts(idx: int) -> str:
        return MTS_LADDER[min(idx, len(MTS_LADDER) - 1)]


_ENGINE: EdgeTriageEngine | None = None


def get_edge_engine() -> EdgeTriageEngine:
    global _ENGINE
    if _ENGINE is None:
        from app.core.config import settings

        _ENGINE = EdgeTriageEngine(
            models_dir=settings.EDGE_MODELS_DIR, cache_db=settings.EDGE_CACHE_DB
        )
    return _ENGINE
