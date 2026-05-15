"""Initial schema — NUREN clinical platform.

Creates:
  - Extensions: pgcrypto, vector (pgvector), timescaledb
  - Tables:    patients, clinical_events, biomarker_readings (hypertable),
               document_embeddings (HNSW index), vision_analysis_log,
               user_accounts, ai_decision_log, hospital_directory
  - All indexes required for the runtime queries described in the spec.

Revision ID: 0001
Revises:
Create Date: 2026-05-15
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Extensions ──────────────────────────────────────────────────
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    # TimescaleDB is preinstalled on the timescaledb-ha image; the
    # CREATE EXTENSION call is a no-op there but harmless on plain pg.
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")

    # ── patients (tokenized PHI) ────────────────────────────────────
    op.execute(
        """
        CREATE TABLE patients (
            patient_token       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            country_code        CHAR(2) NOT NULL,
            encrypted_identity  BYTEA NOT NULL,
            age_range           VARCHAR(10),
            biological_sex      CHAR(1) CHECK (biological_sex IN ('M', 'F', 'O', 'U')),
            comorbidity_score   SMALLINT DEFAULT 0,
            created_at          TIMESTAMPTZ DEFAULT NOW(),
            updated_at          TIMESTAMPTZ DEFAULT NOW()
        )
        """
    )

    # ── clinical_events (FHIR R4 resources as JSONB) ────────────────
    op.execute(
        """
        CREATE TABLE clinical_events (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            patient_token       UUID NOT NULL REFERENCES patients(patient_token) ON DELETE CASCADE,
            resource_type       VARCHAR(50) NOT NULL,
            resource_id         VARCHAR(100) UNIQUE NOT NULL,
            fhir_resource       JSONB NOT NULL,
            stage               VARCHAR(20) CHECK (stage IN ('PRE_TRIAGE', 'TRIAGE', 'POST_TRIAGE', 'DISCHARGE')),
            created_at          TIMESTAMPTZ DEFAULT NOW(),
            created_by_token    UUID NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX idx_clinical_events_patient ON clinical_events(patient_token, resource_type)")
    op.execute("CREATE INDEX idx_clinical_events_stage ON clinical_events(stage, created_at DESC)")
    op.execute("CREATE INDEX idx_fhir_resource ON clinical_events USING GIN (fhir_resource)")

    # ── biomarker_readings (TimescaleDB hypertable) ────────────────
    op.execute(
        """
        CREATE TABLE biomarker_readings (
            time                TIMESTAMPTZ NOT NULL,
            patient_token       UUID NOT NULL,
            metric              VARCHAR(50) NOT NULL,
            value               DOUBLE PRECISION NOT NULL,
            unit                VARCHAR(20) NOT NULL,
            source              VARCHAR(30) DEFAULT 'manual',
            device_id           VARCHAR(100),
            quality_flag        VARCHAR(20) DEFAULT 'normal'
        )
        """
    )
    # Best-effort hypertable conversion: skip silently if timescaledb not loaded
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'timescaledb') THEN
            PERFORM create_hypertable('biomarker_readings', 'time', chunk_time_interval => INTERVAL '1 day', if_not_exists => TRUE);
            BEGIN
              PERFORM add_compression_policy('biomarker_readings', INTERVAL '7 days');
            EXCEPTION WHEN OTHERS THEN
              NULL;
            END;
          END IF;
        END$$;
        """
    )
    op.execute("CREATE INDEX idx_biomarkers_patient_time ON biomarker_readings(patient_token, time DESC)")

    # ── document_embeddings (pgvector RAG) ──────────────────────────
    op.execute(
        """
        CREATE TABLE document_embeddings (
            id                  BIGSERIAL PRIMARY KEY,
            country_code        CHAR(2) NOT NULL,
            doc_type            VARCHAR(50) NOT NULL,
            source_file         VARCHAR(500) NOT NULL,
            content             TEXT NOT NULL,
            embedding           VECTOR(768) NOT NULL,
            indexed_at          TIMESTAMPTZ DEFAULT NOW(),
            valid_until         DATE,
            language            CHAR(2) DEFAULT 'es'
        )
        """
    )
    op.execute(
        """
        CREATE INDEX idx_embedding_hnsw
        ON document_embeddings USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64)
        """
    )
    op.execute("CREATE INDEX idx_doc_country_type ON document_embeddings(country_code, doc_type)")

    # ── vision_analysis_log ─────────────────────────────────────────
    op.execute(
        """
        CREATE TABLE vision_analysis_log (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            patient_token       UUID NOT NULL REFERENCES patients(patient_token) ON DELETE CASCADE,
            analyzed_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            image_type          VARCHAR(20) NOT NULL,
            analysis_mode       VARCHAR(20) NOT NULL,
            vision_result_json  JSONB NOT NULL,
            rag_context_string  TEXT NOT NULL,
            validation_status   VARCHAR(20) NOT NULL,
            performed_by_token  UUID NOT NULL,
            reviewed_by_doctor  BOOLEAN DEFAULT FALSE,
            doctor_override     TEXT
        )
        """
    )
    op.execute("CREATE INDEX idx_vision_log_patient ON vision_analysis_log(patient_token, analyzed_at DESC)")

    # ── user_accounts (RBAC) ────────────────────────────────────────
    op.execute(
        """
        CREATE TABLE user_accounts (
            user_token          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            username            VARCHAR(100) UNIQUE NOT NULL,
            password_hash       VARCHAR(255) NOT NULL,
            role                VARCHAR(30) NOT NULL,
            full_name           VARCHAR(200),
            hospital_id         UUID,
            country_code        CHAR(2) NOT NULL,
            totp_secret         VARCHAR(100),
            is_active           BOOLEAN DEFAULT TRUE,
            last_login          TIMESTAMPTZ,
            linked_patient_token UUID,
            created_at          TIMESTAMPTZ DEFAULT NOW()
        )
        """
    )
    op.execute("CREATE INDEX idx_user_role ON user_accounts(role, country_code)")

    # ── ai_decision_log (human-in-the-loop audit) ──────────────────
    op.execute(
        """
        CREATE TABLE ai_decision_log (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            patient_token       UUID NOT NULL,
            user_token          UUID NOT NULL,
            agent_name          VARCHAR(50) NOT NULL,
            ai_suggestion       JSONB NOT NULL,
            validation_grades   JSONB,
            doctor_action       VARCHAR(20) CHECK (doctor_action IN ('validated', 'rejected', 'adjusted', 'pending')),
            doctor_comment      TEXT,
            decided_at          TIMESTAMPTZ DEFAULT NOW()
        )
        """
    )
    op.execute("CREATE INDEX idx_ai_decision_patient ON ai_decision_log(patient_token, decided_at DESC)")
    op.execute("CREATE INDEX idx_ai_decision_agent ON ai_decision_log(agent_name, doctor_action)")

    # ── hospital_directory (routing) ────────────────────────────────
    op.execute(
        """
        CREATE TABLE hospital_directory (
            hospital_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name                VARCHAR(200) NOT NULL,
            country_code        CHAR(2) NOT NULL,
            city                VARCHAR(100),
            lat                 DOUBLE PRECISION,
            lng                 DOUBLE PRECISION,
            specialties         TEXT[] DEFAULT '{}',
            bed_count_total     INTEGER DEFAULT 0,
            bed_count_available INTEGER DEFAULT 0,
            icu_count_available INTEGER DEFAULT 0,
            updated_at          TIMESTAMPTZ DEFAULT NOW()
        )
        """
    )
    op.execute("CREATE INDEX idx_hospital_country ON hospital_directory(country_code)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS hospital_directory CASCADE")
    op.execute("DROP TABLE IF EXISTS ai_decision_log CASCADE")
    op.execute("DROP TABLE IF EXISTS user_accounts CASCADE")
    op.execute("DROP TABLE IF EXISTS vision_analysis_log CASCADE")
    op.execute("DROP TABLE IF EXISTS document_embeddings CASCADE")
    op.execute("DROP TABLE IF EXISTS biomarker_readings CASCADE")
    op.execute("DROP TABLE IF EXISTS clinical_events CASCADE")
    op.execute("DROP TABLE IF EXISTS patients CASCADE")
