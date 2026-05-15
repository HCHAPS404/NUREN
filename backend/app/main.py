"""NUREN — FastAPI entrypoint.

Wires together:
  • Middleware stack (RBAC → PHI sanitization → audit logger)
  • All 11 versioned routers under /api/v1/*
  • CORS for the 4 frontend apps in development
  • OpenAPI docs (development only)

In production set ENVIRONMENT=production and ensure the HTTPS redirect
middleware is enabled by your TLS terminator (e.g. Cloud Run, nginx).
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from app.api.v1 import (
    admin,
    agents,
    ambulance,
    auth,
    fhir,
    gamification,
    governance,
    patients,
    triage,
    voice,
    ward,
)
from app.core.config import settings
from app.core.logging import configure_logging, logger
from app.middleware.audit_logger import AuditLoggerMiddleware
from app.middleware.phi_tokenizer import PHITokenizationMiddleware
from app.middleware.rbac import RBACMiddleware

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "nuren_startup",
        environment=settings.ENVIRONMENT,
        llm_provider=settings.LLM_PROVIDER,
        country_default=settings.DEFAULT_COUNTRY_CODE,
    )
    yield
    logger.info("nuren_shutdown")


app = FastAPI(
    title="NUREN — Clinical AI Triage Platform",
    description=(
        "End-to-end AI clinical platform: pre-triage (ambulance), active "
        "triage (ER), post-triage (ward/ICU), patient/family portal. "
        "Powered by Google ADK, Gemini/MedGemma, and Veea Lobster Trap."
    ),
    version="4.0.0",
    docs_url="/api/docs" if not settings.is_production else None,
    redoc_url="/api/redoc" if not settings.is_production else None,
    openapi_url="/api/openapi.json" if not settings.is_production else None,
    lifespan=lifespan,
)

# ── Rate limiting ───────────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address, default_limits=["120/minute"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, lambda r, e: limiter._rate_limit_exceeded_handler(r, e))  # type: ignore[arg-type]
app.add_middleware(SlowAPIMiddleware)

# ── Middleware stack (executed outer→inner) ─────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["x-lobster-flags", "x-request-duration-ms"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts_list + ["*"])
app.add_middleware(AuditLoggerMiddleware)
app.add_middleware(PHITokenizationMiddleware)
app.add_middleware(RBACMiddleware)


# ── Routers (versioned under /api/v1) ───────────────────────────────
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(patients.router, prefix="/api/v1/patients", tags=["patients"])
app.include_router(triage.router, prefix="/api/v1/triage", tags=["triage"])
app.include_router(ambulance.router, prefix="/api/v1/ambulance", tags=["ambulance"])
app.include_router(ward.router, prefix="/api/v1/ward", tags=["ward"])
app.include_router(agents.router, prefix="/api/v1/agents", tags=["agents"])
app.include_router(fhir.router, prefix="/api/v1/fhir", tags=["fhir"])
app.include_router(voice.router, prefix="/api/v1/voice", tags=["voice"])
app.include_router(governance.router, prefix="/api/v1/governance", tags=["governance"])
app.include_router(gamification.router, prefix="/api/v1/gamification", tags=["gamification"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["admin"])


# ── Health & root ───────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
async def root() -> dict[str, str]:
    return {
        "name": "NUREN Clinical AI Platform",
        "version": "4.0.0",
        "docs": "/api/docs" if not settings.is_production else "disabled",
    }


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.ENVIRONMENT}


@app.get("/api/v1/health", tags=["health"])
async def health_v1() -> dict[str, str]:
    return await health()
