"""Loader — Colombia (SIVIGILA / Minsalud / DANE).

Drop raw files into `backend/app/data/raw/CO/` then run:

    python -m app.data.loaders.load_colombia

SIVIGILA microdatos: https://portalsivigila.ins.gov.co/Paginas/Buscador.aspx
"""

from __future__ import annotations

import logging
from pathlib import Path

from app.data.indexer import get_indexer

logger = logging.getLogger(__name__)

SIVIGILA_SEMANTIC_COLUMNS = [
    "cod_eve",
    "nombre_evento",
    "departamento",
    "municipio",
    "edad",
    "sexo",
    "semana_epi",
    "ajuste",
    "fecha_ini_sin",
    "hospital_o_no",
]
SIVIGILA_GROUP_SUMMARY_COLUMNS = ["nombre_evento", "departamento"]

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw" / "CO"

COLOMBIA_FILES: list[tuple[str, str]] = [
    ("sivigila_dengue_2023.csv", "epidemiology"),
    ("sivigila_malaria_2023.csv", "epidemiology"),
    ("sivigila_ira_2023.csv", "epidemiology"),
    ("sivigila_covid_2023.csv", "epidemiology"),
    ("guia_clinica_iam_colombia.pdf", "clinical_guideline"),
    ("guia_clinica_sepsis_colombia.pdf", "clinical_guideline"),
    ("guia_clinica_ictus_colombia.pdf", "clinical_guideline"),
    ("guia_clinica_diabetes_colombia.pdf", "clinical_guideline"),
    ("formulario_nacional_medicamentos_co.csv", "pharmacopeia"),
    ("dane_mortalidad_causas_colombia.csv", "epidemiology"),
]


def main() -> None:
    indexer = get_indexer()
    total_indexed = 0
    for filename, doc_type in COLOMBIA_FILES:
        path = RAW_DIR / filename
        if not path.exists():
            logger.info("skip_missing: %s", path)
            continue
        try:
            if doc_type == "epidemiology" and filename.endswith(".csv"):
                count = indexer.index_csv_epidemiology(
                    path,
                    country_code="CO",
                    semantic_columns=SIVIGILA_SEMANTIC_COLUMNS,
                    group_summary_columns=SIVIGILA_GROUP_SUMMARY_COLUMNS,
                )
            elif doc_type == "clinical_guideline":
                count = indexer.index_clinical_guideline(path, "CO")
            elif doc_type == "pharmacopeia":
                count = indexer.index_pharmacopeia(path, "CO")
            else:
                count = 0
            total_indexed += count
            logger.info("indexed %s chunks from %s", count, path.name)
        except Exception as exc:
            logger.exception("failed_indexing %s: %s", path, exc)

    logger.info("colombia_load_complete total_chunks=%s", total_indexed)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    main()
