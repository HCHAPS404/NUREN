"""Loader — Mexico (IMSS / SINAVE / INSP)."""

from __future__ import annotations

import logging
from pathlib import Path

from app.data.indexer import get_indexer

logger = logging.getLogger(__name__)
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "MX"

MX_FILES: list[tuple[str, str]] = [
    ("imss_dx_principales.csv", "epidemiology"),
    ("sinave_dengue_mx.csv", "epidemiology"),
    ("guia_diabetes_imss.pdf", "clinical_guideline"),
]

MX_SEMANTIC_COLS = ["clave_dx", "diagnostico", "entidad_federativa", "grupo_edad", "sexo"]


def main() -> None:
    indexer = get_indexer()
    total = 0
    for filename, doc_type in MX_FILES:
        path = RAW_DIR / filename
        if not path.exists():
            logger.info("skip_missing: %s", path)
            continue
        if doc_type == "epidemiology" and filename.endswith(".csv"):
            total += indexer.index_csv_epidemiology(
                path, country_code="MX",
                semantic_columns=MX_SEMANTIC_COLS,
                group_summary_columns=["diagnostico"],
            )
        elif doc_type == "clinical_guideline":
            total += indexer.index_clinical_guideline(path, "MX")
    logger.info("mexico_load_complete total_chunks=%s", total)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
