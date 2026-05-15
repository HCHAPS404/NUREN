"""Loader — USA (MIMIC-IV / CDC Wonder / NIH).

Drop raw files into `backend/app/data/raw/US/` then run:

    python -m app.data.loaders.load_usa
"""

from __future__ import annotations

import logging
from pathlib import Path

from app.data.indexer import get_indexer

logger = logging.getLogger(__name__)

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "US"

US_FILES: list[tuple[str, str]] = [
    ("mimic_iv_diagnoses_summary.csv", "epidemiology"),
    ("cdc_wonder_mortality_us.csv", "epidemiology"),
    ("aha_acls_guideline.pdf", "clinical_guideline"),
    ("uspstf_recommendations.pdf", "clinical_guideline"),
]

MIMIC_SEMANTIC_COLS = ["subject_id", "icd_code", "icd_title", "age_bucket", "gender"]


def main() -> None:
    indexer = get_indexer()
    total = 0
    for filename, doc_type in US_FILES:
        path = RAW_DIR / filename
        if not path.exists():
            logger.info("skip_missing: %s", path)
            continue
        if doc_type == "epidemiology" and filename.endswith(".csv"):
            total += indexer.index_csv_epidemiology(
                path,
                country_code="US",
                semantic_columns=MIMIC_SEMANTIC_COLS,
                group_summary_columns=["icd_title"],
            )
        elif doc_type == "clinical_guideline":
            total += indexer.index_clinical_guideline(path, "US")
    logger.info("usa_load_complete total_chunks=%s", total)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
