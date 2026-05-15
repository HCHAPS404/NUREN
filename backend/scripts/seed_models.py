"""Generate placeholder ML artifacts so the deterioration pipeline runs.

  • Trains a tiny GradientBoosting model on synthetic data (4h + 8h)
  • Fits a StandardScaler
  • Saves .pkl artifacts to `models/saved/`

This is NOT a clinically meaningful model — it exists only so the
pipeline returns deterministic, validated outputs during skeleton
bring-up. Real models are trained via federated learning over real
hospital data; see `app/ml/federated_trainer.py`.

Run inside the backend container:
    docker compose exec backend python -m scripts.seed_models
"""

from __future__ import annotations

import logging
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler

from app.core.config import settings
from app.models.deterioration_predictor import FEATURES

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("seed_models")


def synthesize(n: int = 4000, seed: int = 42):
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.0, size=(n, len(FEATURES)))
    # Label: high probability when SpO2 trend or HR is extreme.
    logit_4h = -2.0 + 1.4 * x[:, FEATURES.index("spo2_trend_slope_4h")] * -1
    logit_4h += 0.9 * x[:, FEATURES.index("news2_score_current")]
    logit_4h += 0.4 * x[:, FEATURES.index("hr_max_1h")]
    prob_4h = 1.0 / (1.0 + np.exp(-logit_4h))
    y_4h = (rng.random(n) < prob_4h).astype(int)
    y_8h = (rng.random(n) < np.clip(prob_4h + 0.1, 0, 1)).astype(int)
    return x, y_4h, y_8h


def main() -> None:
    out_dir = Path(settings.DETERIORATION_MODEL_PATH)
    out_dir.mkdir(parents=True, exist_ok=True)
    version = settings.DETERIORATION_MODEL_VERSION

    x, y4, y8 = synthesize()
    scaler = StandardScaler().fit(x)
    x_scaled = scaler.transform(x)

    gb_4h = GradientBoostingClassifier(n_estimators=80, max_depth=3, random_state=42).fit(x_scaled, y4)
    gb_8h = GradientBoostingClassifier(n_estimators=80, max_depth=3, random_state=43).fit(x_scaled, y8)

    joblib.dump(scaler, out_dir / f"scaler_v{version}.pkl")
    joblib.dump(gb_4h, out_dir / f"gb_4h_v{version}.pkl")
    joblib.dump(gb_8h, out_dir / f"gb_8h_v{version}.pkl")
    logger.info("seeded placeholder deterioration models in %s", out_dir)


if __name__ == "__main__":
    main()
