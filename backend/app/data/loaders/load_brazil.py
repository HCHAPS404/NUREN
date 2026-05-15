"""Loader — Brazil (DATASUS / SINAN / SIM / SIHSUS)."""

from __future__ import annotations

import logging
from pathlib import Path

from app.data.indexer import get_indexer

logger = logging.getLogger(__name__)
RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "BR"

BR_FILES: list[tuple[str, str]] = [
    ("sinan_arboviroses_br.csv", "epidemiology"),
    ("datasus_internacoes_sus.csv", "epidemiology"),
    ("protocolo_sepse_anvisa.pdf", "clinical_guideline"),
]

BR_SEMANTIC_COLS = ["co_cid", "no_cid", "uf", "municipio", "idade", "sexo", "semana_epi"]


def main() -> None:
    indexer = get_indexer()
    total = 0
    for filename, doc_type in BR_FILES:
        path = RAW_DIR / filename
        if not path.exists():
            logger.info("skip_missing: %s", path)
            continue
        if doc_type == "epidemiology" and filename.endswith(".csv"):
            total += indexer.index_csv_epidemiology(
                path, country_code="BR",
                semantic_columns=BR_SEMANTIC_COLS,
                group_summary_columns=["no_cid", "uf"],
            )
        elif doc_type == "clinical_guideline":
            total += indexer.index_clinical_guideline(path, "BR")
    logger.info("brazil_load_complete total_chunks=%s", total)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
