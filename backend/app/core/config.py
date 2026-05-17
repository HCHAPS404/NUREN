"""Centralized application configuration.

All settings are loaded from environment variables (`.env` file or process env).
Use `from app.core.config import settings` everywhere — never read os.environ
directly outside of this module.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ─────────────────────────────────────────────────
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    SECRET_KEY: str = "change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALLOWED_HOSTS: str = "localhost,127.0.0.1"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:5174,http://localhost:5175,http://localhost:19006"

    # ── LLM provider switch ─────────────────────────────────────────
    LLM_PROVIDER: Literal["gemini", "vertex", "ollama", "medgemma", "mock"] = "mock"
    LLM_DEFAULT_MODEL: str = "gemini-2.5-flash"

    GEMINI_API_KEY: str = ""
    GEMINI_FLASH_MODEL: str = "gemini-2.5-flash"
    GEMINI_PRO_MODEL: str = "gemini-2.5-pro"

    VERTEX_AI_PROJECT: str = ""
    VERTEX_AI_LOCATION: str = "us-central1"
    GOOGLE_APPLICATION_CREDENTIALS: str = ""

    MEDGEMMA_BASE_URL: str = "http://medgemma-server:8000/v1"
    MEDGEMMA_4B_MODEL: str = "medgemma-4b-it"
    MEDGEMMA_27B_MODEL: str = "medgemma-27b-it"

    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_MODEL: str = "gemma2:9b"
    OLLAMA_VISION_MODEL: str = "llava:13b"

    # ── Lobster Trap ────────────────────────────────────────────────
    LOBSTER_TRAP_URL: str = "http://lobstertrap:8080"
    LOBSTER_AUDIT_LOG: str = "/var/log/lobstertrap/nuren-audit.jsonl"
    LOBSTER_GOVERNANCE_METRICS: str = "/var/log/lobstertrap/governance-metrics.json"
    LOBSTER_POLICY_FILE: str = "/etc/lobstertrap/policy.yaml"
    LOBSTER_ENFORCED: bool = True

    # ── Database ────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://nuren:nuren_dev_password@postgres:5432/nuren_db"
    DATABASE_SYNC_URL: str = "postgresql://nuren:nuren_dev_password@postgres:5432/nuren_db"
    POSTGRES_USER: str = "nuren"
    POSTGRES_PASSWORD: str = "nuren_dev_password"
    POSTGRES_DB: str = "nuren_db"

    # ── Redis ───────────────────────────────────────────────────────
    REDIS_URL: str = "redis://redis:6379/0"

    # ── MinIO ───────────────────────────────────────────────────────
    MINIO_ENDPOINT: str = "minio:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_SECURE: bool = False
    MINIO_BUCKET_IMAGES: str = "patient-images"
    MINIO_BUCKET_AUDIO: str = "audio-notes"
    MINIO_BUCKET_FHIR: str = "fhir-exports"

    # ── Embeddings ──────────────────────────────────────────────────
    EMBEDDING_PROVIDER: Literal["vertex", "sentence-transformers", "mock"] = "mock"
    EMBEDDING_MODEL: str = "text-multilingual-embedding-002"
    EMBEDDING_DIMENSION: int = 768

    # ── Federated Learning ──────────────────────────────────────────
    FL_SERVER_URL: str = "fl.nuren.internal:8888"
    FL_ENABLED: bool = False
    FL_LOCAL_EPOCHS: int = 3
    HOSPITAL_ID: str = "H-DEV-LOCAL-001"

    # ── Edge AI ─────────────────────────────────────────────────────
    EDGE_MODELS_DIR: str = "edge/models"
    EDGE_CACHE_DB: str = "edge/hospital_cache.db"
    HOSPITAL_CACHE_TTL_SECONDS: int = 900

    # ── Whisper STT ─────────────────────────────────────────────────
    WHISPER_MODEL_SIZE: Literal["tiny", "base", "small", "medium", "large"] = "base"
    WHISPER_LANGUAGE: str = "es"
    WHISPER_DEVICE: Literal["cpu", "cuda"] = "cpu"

    # ── Deterioration Model ─────────────────────────────────────────
    DETERIORATION_MODEL_PATH: str = "models/saved"
    DETERIORATION_MODEL_VERSION: str = "1.0.0"
    DETERIORATION_WARNING_THRESHOLD: float = 0.40
    DETERIORATION_CRITICAL_THRESHOLD: float = 0.70

    # ── Encryption ──────────────────────────────────────────────────
    PHI_ENCRYPTION_KEY: str = ""
    KMS_KEY_ID: str = ""

    # ── Compliance ──────────────────────────────────────────────────
    DEFAULT_COUNTRY_CODE: str = "CO"
    AUDIT_LOG_RETENTION_DAYS: int = 2555
    CLINICAL_RECORD_RETENTION_YEARS: int = 20

    # ── Computed properties ─────────────────────────────────────────
    @computed_field  # type: ignore[prop-decorator]
    @property
    def allowed_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.ALLOWED_HOSTS.split(",") if h.strip()]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
