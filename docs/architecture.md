# NUREN — Architecture Overview

This document complements the master specification with implementation-level
references into the code.

## Top-level layout

```
nuren-platform/
├── backend/              FastAPI + ADK + ML pipeline
├── frontend/
│   ├── apps/             4 client apps (Vite + React, Expo)
│   └── packages/         shared design system, API client, auth
├── infrastructure/       Docker Compose, Terraform stubs
├── lobstertrap/          AI governance proxy + policy YAML
└── docs/                 (this folder)
```

## Request flow (active triage)

```
ER tablet ──► FastAPI /api/v1/triage/analyze
                 │
                 ├─ ADK Coordinator (NURENCoordinator)
                 │    ├─ TriageAgent
                 │    ├─ DiagnosticAgent ──► RAG pgvector (country-specific)
                 │    └─ ValidationAgent (E1-E4 grading)
                 │           │
                 │           └─ All calls via Lobster Trap :8080
                 │                    └─ Gemini 2.5 / MedGemma
                 │
                 ├─ FHIR Encounter + Observation persisted in clinical_events
                 └─ ai_decision_log entry for human-in-the-loop tracking
```

## Vision pipeline (Section 4 of the spec)

Camera frames are never sent raw to agents. The pipeline is:

1. `vision/medgemma_client.py` → vision LLM call (JSON-only output)
2. Pydantic validation against `vision/schemas.ClinicalVisionResult`
3. Physiological range check
4. `to_rag_context_string()` produces a structured natural-language string
5. The string is concatenated into the agent prompt by
   [`backend/app/agents/tools/rag_query.py`](../backend/app/agents/tools/rag_query.py)

## Key files

- [`backend/app/main.py`](../backend/app/main.py)
- [`backend/app/core/config.py`](../backend/app/core/config.py)
- [`backend/app/agents/coordinator.py`](../backend/app/agents/coordinator.py)
- [`backend/app/agents/llm_provider.py`](../backend/app/agents/llm_provider.py)
- [`backend/app/vision/schemas.py`](../backend/app/vision/schemas.py)
- [`backend/app/data/indexer.py`](../backend/app/data/indexer.py)
- [`backend/app/models/deterioration_predictor.py`](../backend/app/models/deterioration_predictor.py)
- [`backend/alembic/versions/0001_initial_schema.py`](../backend/alembic/versions/0001_initial_schema.py)
- [`lobstertrap/proxy/proxy.py`](../lobstertrap/proxy/proxy.py)
- [`lobstertrap/nuren-healthcare-policy.yaml`](../lobstertrap/nuren-healthcare-policy.yaml)
