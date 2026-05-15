# NUREN

### Plataforma de triaje clínico con IA · Pre-triage → Urgencias → UCI → Portal familiar

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Google ADK](https://img.shields.io/badge/Google_ADK-multi--agent-4285F4?logo=google&logoColor=white)](https://google.github.io/adk-docs/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![License: Propietaria](https://img.shields.io/badge/License-Propietaria_(ver_LICENSE)-CC0000)](LICENSE)

**NUREN** (*Neural Unified Response & Emergency Network*) es un monorepo listo para demo que cubre el ciclo completo de atención de urgencias: desde la ambulancia (edge + sync), pasando por triaje activo en sala de emergencias, monitoreo post-triage en planta/UCI, hasta un portal para pacientes y representantes legales.

> **Versión del esqueleto:** 4.0 · Pensado para **TechEx Intelligent Enterprise Solutions** y despliegue Google-first (Gemini / Vertex AI / ADK), con gobernanza obligatoria vía **Veea Lobster Trap**.

---

## Tabla de contenidos

1. [Por qué NUREN](#por-qué-nuren)
2. [Requisitos del hackathon](#requisitos-del-hackathon)
3. [Demo en 5 minutos](#demo-en-5-minutos)
4. [Arquitectura](#arquitectura)
5. [Stack tecnológico](#stack-tecnológico)
6. [Requisitos previos](#requisitos-previos)
7. [Instalación y ejecución](#instalación-y-ejecución)
8. [URLs y credenciales de demo](#urls-y-credenciales-de-demo)
9. [Los 4 escenarios de usuario](#los-4-escenarios-de-usuario)
10. [Comandos útiles](#comandos-útiles)
11. [Estructura del repositorio](#estructura-del-repositorio)
12. [Documentación adicional](#documentación-adicional)
13. [Cumplimiento clínico y legal](#cumplimiento-clínico-y-legal)
14. [Licencia y propiedad intelectual](#licencia-y-propiedad-intelectual)
15. [Equipo](#equipo)

---

## Por qué NUREN

| Problema | Solución NUREN |
|----------|----------------|
| Triage manual lento y heterogéneo | **6 agentes ADK** especializados + cola MTS en tiempo real |
| IA sin trazabilidad ni control de PHI | **Lobster Trap** obligatorio: redacción PHI, anti-injection, auditoría HIPAA |
| Diagnósticos “alucinados” sin evidencia | **ValidationAgent** con grados E1–E4; bloqueo automático de contradicciones |
| Datos clínicos por país dispersos | **RAG pgvector** por `country_code` (CO, US, MX, BR, GL) |
| Deterioro no detectado a tiempo | **ML + NEWS2 + SHAP** en planta; edge ONNX en ambulancia |
| Familias sin información clara | **Portal móvil** con anatomía 3D y lenguaje comprensible |

NUREN **no emite diagnósticos definitivos**: es **CDS** (Clinical Decision Support) con humano en el bucle — cada sugerencia queda en `ai_decision_log` hasta que el médico valida, rechaza o ajusta.

---

## Requisitos del hackathon

| Requisito | Cómo lo cumple NUREN | Dónde verlo |
|-----------|----------------------|-------------|
| **Veea Lobster Trap** (obligatorio) | Proxy entre agentes y LLM; aplica `nuren-healthcare-policy.yaml` | [`lobstertrap/`](lobstertrap/) · `:8080/metrics` |
| **Google ADK multi-agente** | `NURENCoordinator` + 6 sub-agentes | [`backend/app/agents/coordinator.py`](backend/app/agents/coordinator.py) |
| **Enterprise AI Governance** | Dashboard métricas + audit JSONL + RBAC | `/api/v1/governance/*` · [`rbac.py`](backend/app/security/rbac.py) |
| **FHIR R4** | Recursos JSONB + endpoints SMART | `/api/v1/fhir/*` · [`fhir/resources.py`](backend/app/fhir/resources.py) |

**Flujo de gobernanza (obligatorio):**

```
Agente ADK  →  Lobster Trap :8080  →  Gemini / Vertex / Ollama
                  │
                  ├─ Redacción PHI
                  ├─ Bloqueo prompt-injection
                  ├─ Flag alucinaciones fisiológicas
                  └─ Audit log JSONL (7 años retención configurada)
```

---

## Demo en 5 minutos

Para jurados que solo quieren ver que funciona **sin API keys**:

```bash
git clone https://github.com/HCHAPS404/NUREN.git && cd NUREN
cp .env.example .env                          # LLM_PROVIDER=mock ya viene por defecto
make up                                       # ~2 min: Postgres, Redis, MinIO, Lobster Trap, API
make migrate && make seed                     # Schema + usuarios demo + modelos ML placeholder
pnpm install && pnpm dev                      # 3 PWAs en paralelo
```

**Abrir en el navegador:**

| Servicio | URL |
|----------|-----|
| API + Swagger | http://localhost:8000/api/docs |
| Lobster Trap (métricas) | http://localhost:8080/metrics |
| Ambulancia (PWA) | http://localhost:5173 |
| Tablet triaje | http://localhost:5174 |
| Dashboard médico | http://localhost:5175 |
| Adminer (base de datos) | http://localhost:8090 |

**Smoke test rápido (sin Docker frontend):**

```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
LLM_PROVIDER=mock pytest tests/ -q
```

---

## Arquitectura

```mermaid
flowchart TB
    subgraph Apps["4 aplicaciones cliente"]
        AMB["ambulance-pwa :5173"]
        TAB["triage-tablet :5174"]
        DOC["doctor-dashboard :5175"]
        PAT["patient-mobile Expo"]
    end

    subgraph API["Backend FastAPI :8000"]
        R1["11 routers REST + WebSocket"]
        ADK["NURENCoordinator + 6 agentes"]
    end

    subgraph Gov["Gobernanza"]
        LT["Lobster Trap :8080"]
        POL["policy.yaml"]
    end

    subgraph Data["Datos"]
        PG[("Postgres 17\npgvector + Timescale")]
        RD[("Redis 7")]
        S3[("MinIO")]
    end

    subgraph LLM["Modelos"]
        GEM["Gemini 2.5 / Vertex"]
        MOCK["mock / Ollama"]
    end

    AMB & TAB & DOC & PAT --> R1
    R1 --> ADK
    ADK --> LT
    LT --> POL
    LT --> GEM
    LT -.-> MOCK
    R1 --> PG & RD & S3
```

**Pipeline de visión (ninguna imagen cruda llega al LLM):**

```
Cámara → MedGemmaVisionClient → ClinicalVisionResult (Pydantic)
       → to_rag_context_string() → contexto del DiagnosticAgent
```

Detalle: [`docs/architecture.md`](docs/architecture.md)

---

## Stack tecnológico

| Capa | Tecnologías |
|------|-------------|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy async, Alembic, Pydantic v2 |
| **IA / Agentes** | Google ADK, `LLMProvider` (gemini · vertex · ollama · medgemma · **mock**) |
| **Gobernanza** | Lobster Trap (proxy FastAPI + YAML) |
| **Datos** | PostgreSQL 17 + pgvector + TimescaleDB, Redis, MinIO |
| **ML** | scikit-learn GBM, SHAP, Flower FL (cliente), ONNX Runtime (edge) |
| **Frontend** | React 18 + Vite (×3), Expo SDK 52, pnpm workspaces, Turborepo |
| **Interoperabilidad** | FHIR R4, LOINC, SNOMED (extensiones NUREN) |
| **Seguridad** | JWT, RBAC (7 roles), MFA TOTP, tokenización PHI en logs |

---

## Requisitos previos

| Herramienta | Versión mínima | Notas |
|-------------|----------------|-------|
| **Docker** + **Docker Compose** | v2+ | Para `make up` (recomendado) |
| **Node.js** | 20+ | Frontends |
| **pnpm** | 9+ | `corepack enable && corepack prepare pnpm@9.12.0 --activate` |
| **Python** | 3.12 | Tests locales sin Docker |
| **Expo Go** (opcional) | — | Solo para `patient-mobile` en dispositivo físico |

**Recursos sugeridos:** 8 GB RAM libres para Docker (Postgres Timescale + backend).

---

## Instalación y ejecución

### Paso 1 — Clonar y configurar entorno

```bash
git clone https://github.com/HCHAPS404/NUREN.git
cd NUREN                # raíz del monorepo

cp .env.example .env
```

**Modos de LLM** (editar `.env`):

| `LLM_PROVIDER` | Necesitas | Cuándo usarlo |
|----------------|-----------|---------------|
| `mock` | Nada | **Demo hackathon / CI** (por defecto) |
| `gemini` | `GEMINI_API_KEY` | Demo con Gemini 2.5 real |
| `vertex` | Cuenta GCP + credenciales | Producción Google Cloud |
| `ollama` | Ollama local | Desarrollo offline con modelos abiertos |
| `medgemma` | Servidor vLLM/Ollama con MedGemma | Hospital on-prem |

### Paso 2 — Infraestructura + backend (Docker)

```bash
make up          # Levanta postgres, redis, minio, lobstertrap, backend
make migrate     # Aplica schema Alembic (8 tablas + extensiones)
make seed        # Usuarios demo + modelos ML placeholder (.pkl)
```

Ver logs si algo falla:

```bash
make logs
# o un servicio concreto:
docker compose -f infrastructure/docker-compose.yml logs -f backend
```

### Paso 3 — Frontends

```bash
pnpm install
pnpm dev         # Arranca ambulance-pwa, triage-tablet, doctor-dashboard en paralelo
```

**App móvil (paciente / familiar):**

```bash
pnpm --filter @nuren/patient-mobile start
# Escanear QR con Expo Go (misma red Wi‑Fi)
```

### Paso 4 (opcional) — Backend solo en local

```bash
make install     # venv Python + pnpm
make dev-back    # uvicorn con hot reload en :8000
```

### Paso 5 (opcional) — Regenerar cliente TypeScript desde OpenAPI

Con el backend corriendo:

```bash
make gen-api     # Escribe frontend/packages/api-client/src/schema.ts
```

---

## URLs y credenciales de demo

Tras `make seed`, existen **4 usuarios de prueba** (contraseñas solo para entorno local):

| Persona | Rol | Usuario | Contraseña | App principal |
|---------|-----|---------|------------|---------------|
| Carlos Mendoza | Paramédico | `carlos.mendoza@ambulancia.test` | `Test@Param2026!` | ambulance-pwa |
| María Torres | Enfermería | `maria.torres@urgencias.test` | `Test@Nurse2026!` | triage-tablet |
| Andrés Vargas | Médico | `andres.vargas@medico.test` | `Test@Doctor2026!` | doctor-dashboard |
| Isabel Ramos | Rep. legal | `isabel.ramos@familiar.test` | `Test@Legal2026!` | patient-mobile |

**Login API:**

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"andres.vargas@medico.test","password":"Test@Doctor2026!"}' | jq
```

En desarrollo, las rutas aceptan peticiones sin token (usuario anónimo con rol `doctor`). En producción configurar `ENVIRONMENT=production`.

---

## Los 4 escenarios de usuario

Cada escenario tiene tests pytest que documentan el flujo esperado:

| # | Persona | Flujo | Test |
|---|---------|-------|------|
| 1 | **Carlos** (paramédico) | Edge scoring → sync → PRE_TRIAGE → routing hospitales | [`scenario_carlos_paramedic.py`](backend/tests/scenarios/scenario_carlos_paramedic.py) |
| 2 | **María** (enfermería) | Cola MTS → Crisis Room → visión heridas → override prioridad | [`scenario_maria_nurse.py`](backend/tests/scenarios/scenario_maria_nurse.py) |
| 3 | **Andrés** (médico) | TRIAGE_ACTIVE → diferenciales E1–E4 → deterioro SHAP → nota SOAP FHIR | [`scenario_andres_doctor.py`](backend/tests/scenarios/scenario_andres_doctor.py) |
| 4 | **Isabel** (familiar) | POST_TRIAGE → resumen legible → consentimiento DocumentReference | [`scenario_isabel_legal_rep.py`](backend/tests/scenarios/scenario_isabel_legal_rep.py) |

```bash
# Todos los escenarios + unitarios
make test-backend

# Un escenario
docker compose -f infrastructure/docker-compose.yml exec backend \
  pytest tests/scenarios/scenario_carlos_paramedic.py -v
```

**Demo manual sugerida para jurados (3 min):**

1. Abrir **triage-tablet** → activar **Crisis Room Mode** (mapa D3 por urgencia MTS).
2. Abrir **doctor-dashboard** → ver `PatientStory`, `AIDecisionCard` con grados de evidencia, `SHAPPlot`.
3. Abrir **http://localhost:8080/metrics** → mostrar políticas Lobster Trap disparadas.
4. En Swagger: `POST /api/v1/agents/coordinator/run` con `stage: "TRIAGE_ACTIVE"`.

---

## Comandos útiles

```bash
make help          # Lista todos los targets
make up            # Docker Compose up
make down          # Parar servicios
make migrate       # Alembic upgrade head
make seed          # Usuarios + modelos ML
make test          # Backend + frontend
make test-backend  # Solo pytest
make dev-front     # Turbo dev (3 PWAs)
make dev-back      # Uvicorn local
make gen-api       # openapi-typescript
make clean         # Cachés y node_modules
```

---

## Estructura del repositorio

```
NUREN/
├── backend/                 # FastAPI, ADK, ML, FHIR, Alembic
│   ├── app/agents/          # Coordinator + tools + LLMProvider
│   ├── app/api/v1/          # 11 routers REST
│   ├── app/vision/          # ClinicalVisionResult + MedGemma client
│   ├── app/data/            # RAG indexer + loaders por país
│   ├── edge/                # ONNX offline (ambulancia)
│   └── tests/scenarios/     # Carlos, María, Andrés, Isabel
├── frontend/
│   ├── apps/                # ambulance-pwa, triage-tablet, doctor-dashboard, patient-mobile
│   └── packages/            # ui-components, api-client, auth
├── lobstertrap/             # policy.yaml + proxy gobernanza
├── infrastructure/          # docker-compose.yml
├── docs/                    # Arquitectura, API, despliegue, diseño
├── LICENSE                  # Licencia propietaria — lectura obligatoria
├── NOTICE                   # Titulares de copyright
├── Makefile
└── .env.example
```

---

## Documentación adicional

| Documento | Contenido |
|-----------|-----------|
| [`docs/architecture.md`](docs/architecture.md) | Flujos, archivos clave, visión pipeline |
| [`docs/api-reference.md`](docs/api-reference.md) | Tabla de endpoints por router |
| [`docs/deployment-guide.md`](docs/deployment-guide.md) | Gemini, Vertex, MedGemma, Lobster Trap oficial |
| [`docs/country-data-guide.md`](docs/country-data-guide.md) | Cómo cargar SIVIGILA, MIMIC, etc. |
| [`docs/design-system.md`](docs/design-system.md) | Tokens MTS, componentes UI |
| [`docs/clinical-validation.md`](docs/clinical-validation.md) | CDS vs dispositivo médico, roadmap FDA/MDR |

---

## Cumplimiento clínico y legal

- NUREN es **herramienta de apoyo a la decisión clínica (CDS)**, no diagnóstico certificado.
- **No sustituye** el criterio del profesional de salud.
- Datos de demo: **sintéticos**. No usar PHI real sin cumplir HIPAA / Ley 1581 (CO) / GDPR.
- PHI en tránsito a LLM: **redactado por Lobster Trap** antes del upstream.
- Retención de auditoría AI: configurable (`AUDIT_LOG_RETENTION_DAYS`, default 2555).

---

## Licencia y propiedad intelectual

Este proyecto está protegido por una **licencia propietaria restrictiva**.

| Permitido | Prohibido sin permiso escrito |
|-----------|-------------------------------|
| Clonar para **evaluar** o **demostrar** en hackathon | Copiar, redistribuir o publicar el código |
| Ejecutar localmente con fines de revisión técnica | Forks públicos, rebrandings o productos derivados |
| Inspeccionar código para aprendizaje **sin redistribuir** | Usar el nombre **NUREN** para suplantar al equipo o al producto |
| | Despliegue clínico real o comercial |

**Texto legal completo:** [`LICENSE`](LICENSE)  
**Titulares y atribuciones:** [`NOTICE`](NOTICE)

> Si deseas licencia comercial, partnership o permiso de uso, contacta al equipo (sección siguiente).  
> **El uso del repositorio implica aceptación de los términos del archivo LICENSE.**

---

## Equipo

| Rol | Nombre | Contacto |
|-----|--------|----------|
| *Actualizar* | [Tu nombre] | [email / LinkedIn] |
| *Actualizar* | [Compañero/a] | [email / LinkedIn] |

**Repositorio / hackathon:** Syntact HK1 · TechEx Intelligent Enterprise Solutions  
**Tagline:** *Del dato al cuidado — con IA gobernada y trazable.*

---

<p align="center">
  <sub>
    NUREN v4.0 · Python 3.12 · FastAPI · Google ADK · Lobster Trap · React · FHIR R4<br/>
    © 2026 Equipo NUREN — Todos los derechos reservados · <a href="LICENSE">LICENSE</a>
  </sub>
</p>
