# Country Data Guide

The `country_code` on each patient determines which RAG collection
the `DiagnosticAgent` queries.

## Adding raw data

1. Drop your CSV / PDF files into `backend/app/data/raw/<COUNTRY>/`.
   The folder is gitignored — clinical data must NEVER be committed.
2. Run the corresponding loader:

```bash
docker compose exec backend python -m app.data.loaders.load_colombia
docker compose exec backend python -m app.data.loaders.load_usa
docker compose exec backend python -m app.data.loaders.load_mexico
docker compose exec backend python -m app.data.loaders.load_brazil
docker compose exec backend python -m app.data.loaders.load_global
```

## Where to download the data

| Country | Primary sources | URL |
|---|---|---|
| CO | SIVIGILA microdatos | <https://portalsivigila.ins.gov.co/Paginas/Buscador.aspx> |
| CO | Minsalud guías clínicas | <https://www.minsalud.gov.co> |
| CO | DANE mortalidad | <https://www.dane.gov.co/index.php/estadisticas-por-tema/salud> |
| US | MIMIC-IV | <https://physionet.org/content/mimiciv/> |
| US | CDC Wonder | <https://wonder.cdc.gov/> |
| MX | IMSS datos abiertos | <https://datos.gob.mx/> |
| BR | DATASUS Tabnet | <https://datasus.saude.gov.br/> |
| GL | WHO Global Health Observatory | <https://www.who.int/data/gho> |

## How country_code is resolved at runtime

See [`backend/app/api/v1/patients.py`](../backend/app/api/v1/patients.py)
function `resolve_country_code(...)`.

Priority:
1. Manual override on patient create
2. Document ID pattern (Colombian cédula, US SSN, Brazilian CPF, Mexican CURP)
3. Fall back to `DEFAULT_COUNTRY_CODE` env var
