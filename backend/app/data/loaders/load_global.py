"""Loader — Global fallback (WHO GHO, ICD-10, SNOMED CT)."""

from __future__ import annotations

import logging
from pathlib import Path

from app.data.indexer import get_indexer

logger = logging.getLogger(__name__)
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "GL"

GLOBAL_FILES: list[tuple[str, str]] = [
    ("who_gho_indicators.csv", "epidemiology"),
    ("icd10_reference.csv", "clinical_guideline"),
    ("who_sepsis_protocol.pdf", "clinical_guideline"),
    ("who_essential_medicines_list.csv", "pharmacopeia"),
]

GLOBAL_SEMANTIC_COLS = ["code", "name", "category", "region", "year"]


def main() -> None:
    indexer = get_indexer()
    total = 0
    for filename, doc_type in GLOBAL_FILES:
        path = RAW_DIR / filename
        if not path.exists():
            logger.info("skip_missing: %s", path)
            continue
        if doc_type == "epidemiology" and filename.endswith(".csv"):
            total += indexer.index_csv_epidemiology(
                path, country_code="GL",
                semantic_columns=GLOBAL_SEMANTIC_COLS,
            )
        elif doc_type == "clinical_guideline":
            total += indexer.index_clinical_guideline(path, "GL")
        elif doc_type == "pharmacopeia":
            total += indexer.index_pharmacopeia(path, "GL")
    logger.info("global_load_complete total_chunks=%s", total)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
