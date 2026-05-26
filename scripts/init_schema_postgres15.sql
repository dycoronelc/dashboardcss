-- =============================================================================
-- Dashboard Radiología — Pacífica Salud
-- Esquema completo PostgreSQL 15 (equivalente a Alembic 001 + 002)
--
-- Uso (como superusuario o dueño de la base):
--   pgAdmin 4: Query Tool → abrir este archivo → Execute (F5)
--   psql:      psql -d pacifica_radiologia -f init_schema_postgres15.sql
--
-- Requisito: postgresql-15-contrib (extensiones citext, pgcrypto)
-- =============================================================================

-- Evitar timeout en script largo (entornos corporativos)
SET idle_in_transaction_session_timeout = '0';
SET statement_timeout = '0';
SET lock_timeout = '600s';

-- -----------------------------------------------------------------------------
-- Limpieza opcional (descomente si repite instalación tras fallo parcial)
-- -----------------------------------------------------------------------------
-- DROP VIEW IF EXISTS analytics.vw_dashboard_daily;
-- DROP SCHEMA IF EXISTS etl CASCADE;
-- DROP SCHEMA IF EXISTS analytics CASCADE;
-- DROP SCHEMA IF EXISTS auth CASCADE;
-- DROP TABLE IF EXISTS public.alembic_version;

-- -----------------------------------------------------------------------------
-- Extensiones y esquemas
-- -----------------------------------------------------------------------------
-- Los tipos de extensión viven en "public". Si pgAdmin usa search_path sin
-- public (p. ej. solo "$user"), falla "type citext does not exist" aunque
-- la extensión exista.
CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;
CREATE EXTENSION IF NOT EXISTS citext WITH SCHEMA public;

SET search_path TO public, auth, analytics, etl;

CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS etl;

-- -----------------------------------------------------------------------------
-- AUTH
-- -----------------------------------------------------------------------------
CREATE TABLE auth.users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email public.citext NOT NULL,
    full_name VARCHAR(160) NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(40) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    must_change_password BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_users_role CHECK (role IN ('admin','radiologia_manager','viewer')),
    CONSTRAINT users_email_key UNIQUE (email)
);

CREATE TABLE auth.user_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users (user_id) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL,
    issued_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    user_agent TEXT,
    ip_address INET,
    CONSTRAINT user_sessions_token_hash_key UNIQUE (token_hash)
);

CREATE UNIQUE INDEX ux_one_active_session_per_user
    ON auth.user_sessions (user_id)
    WHERE revoked_at IS NULL;

CREATE TABLE auth.password_reset_tokens (
    reset_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users (user_id) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT password_reset_tokens_token_hash_key UNIQUE (token_hash)
);

-- Migración 002 — auditoría
CREATE TABLE auth.audit_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type VARCHAR(60) NOT NULL,
    user_id UUID,
    ip_address INET,
    user_agent TEXT,
    resource_type VARCHAR(60),
    resource_id VARCHAR(120),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_audit_events_created_at ON auth.audit_events (created_at);
CREATE INDEX ix_audit_events_event_type ON auth.audit_events (event_type);

-- -----------------------------------------------------------------------------
-- ANALYTICS — dimensiones
-- -----------------------------------------------------------------------------
CREATE TABLE analytics.dim_site (
    site_id SMALLSERIAL PRIMARY KEY,
    site_code VARCHAR(50) NOT NULL,
    site_name VARCHAR(120) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    CONSTRAINT dim_site_site_code_key UNIQUE (site_code)
);

CREATE TABLE analytics.dim_modality (
    modality_id SERIAL PRIMARY KEY,
    modality_code VARCHAR(20) NOT NULL,
    modality_name VARCHAR(120) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    CONSTRAINT dim_modality_modality_code_key UNIQUE (modality_code)
);

CREATE TABLE analytics.dim_patient_class (
    patient_class_id SERIAL PRIMARY KEY,
    source_key VARCHAR(50),
    patient_class_name VARCHAR(120) NOT NULL,
    CONSTRAINT dim_patient_class_source_key_key UNIQUE (source_key)
);

CREATE TABLE analytics.dim_status (
    status_id SERIAL PRIMARY KEY,
    source_status_key INTEGER NOT NULL,
    status_name VARCHAR(120) NOT NULL,
    status_group VARCHAR(60) NOT NULL,
    CONSTRAINT dim_status_source_status_key_key UNIQUE (source_status_key)
);

CREATE TABLE analytics.dim_study (
    study_id SERIAL PRIMARY KEY,
    source_rp_code_key VARCHAR(80),
    study_code VARCHAR(80),
    study_name VARCHAR(250) NOT NULL,
    modality_id INTEGER REFERENCES analytics.dim_modality (modality_id),
    normalized_group VARCHAR(120),
    is_active BOOLEAN NOT NULL DEFAULT true,
    CONSTRAINT dim_study_source_rp_code_key_key UNIQUE (source_rp_code_key)
);

CREATE TABLE analytics.dim_equipment (
    equipment_id SERIAL PRIMARY KEY,
    source_modality_key VARCHAR(80),
    equipment_code VARCHAR(80),
    equipment_name VARCHAR(180),
    site_id SMALLINT REFERENCES analytics.dim_site (site_id),
    modality_id INTEGER REFERENCES analytics.dim_modality (modality_id),
    is_active BOOLEAN NOT NULL DEFAULT true,
    CONSTRAINT dim_equipment_source_modality_key_key UNIQUE (source_modality_key)
);

CREATE TABLE analytics.dim_staff (
    staff_id SERIAL PRIMARY KEY,
    source_person_key_hash VARCHAR(64) NOT NULL,
    staff_code VARCHAR(40),
    display_name VARCHAR(160),
    staff_type VARCHAR(30) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    CONSTRAINT ck_dim_staff_type CHECK (staff_type IN ('RADIOLOGIST','TECHNOLOGIST','OTHER')),
    CONSTRAINT dim_staff_source_person_key_hash_key UNIQUE (source_person_key_hash)
);

-- -----------------------------------------------------------------------------
-- ANALYTICS — hechos y agregados
-- -----------------------------------------------------------------------------
CREATE TABLE analytics.fact_imaging_study (
    fact_id BIGSERIAL PRIMARY KEY,
    source_site_worklist_key VARCHAR(100) NOT NULL,
    source_pps_key VARCHAR(100),
    site_id SMALLINT NOT NULL REFERENCES analytics.dim_site (site_id),
    modality_id INTEGER REFERENCES analytics.dim_modality (modality_id),
    study_id INTEGER REFERENCES analytics.dim_study (study_id),
    patient_class_id INTEGER REFERENCES analytics.dim_patient_class (patient_class_id),
    status_id INTEGER REFERENCES analytics.dim_status (status_id),
    equipment_id INTEGER REFERENCES analytics.dim_equipment (equipment_id),
    radiologist_id INTEGER REFERENCES analytics.dim_staff (staff_id),
    technologist_id INTEGER REFERENCES analytics.dim_staff (staff_id),
    scheduled_on_at TIMESTAMPTZ,
    scheduled_for_at TIMESTAMPTZ,
    performed_at TIMESTAMPTZ,
    approved_at TIMESTAMPTZ,
    last_report_version INTEGER,
    has_addendum BOOLEAN NOT NULL DEFAULT false,
    addendum_count INTEGER NOT NULL DEFAULT 0,
    agenda_wait_minutes INTEGER,
    report_turnaround_minutes INTEGER,
    same_day_report BOOLEAN,
    within_sla BOOLEAN,
    sla_minutes INTEGER,
    procedure_weight NUMERIC(10, 2),
    updated_from_source_at TIMESTAMPTZ,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT fact_imaging_study_source_site_worklist_key_key UNIQUE (source_site_worklist_key)
);

CREATE INDEX ix_fact_performed_at ON analytics.fact_imaging_study (performed_at);
CREATE INDEX ix_fact_approved_at ON analytics.fact_imaging_study (approved_at);
CREATE INDEX ix_fact_site_modality_date ON analytics.fact_imaging_study (site_id, modality_id, performed_at);
CREATE INDEX ix_fact_status ON analytics.fact_imaging_study (status_id);

CREATE TABLE analytics.agg_daily_operations (
    metric_date DATE NOT NULL,
    site_id SMALLINT NOT NULL REFERENCES analytics.dim_site (site_id),
    modality_id INTEGER NOT NULL REFERENCES analytics.dim_modality (modality_id),
    patient_class_id INTEGER NOT NULL REFERENCES analytics.dim_patient_class (patient_class_id),
    study_id INTEGER NOT NULL REFERENCES analytics.dim_study (study_id),
    equipment_id INTEGER NOT NULL REFERENCES analytics.dim_equipment (equipment_id),
    performed_count INTEGER NOT NULL DEFAULT 0,
    reported_count INTEGER NOT NULL DEFAULT 0,
    scheduled_count INTEGER NOT NULL DEFAULT 0,
    unique_patient_day_count INTEGER,
    avg_agenda_wait_minutes NUMERIC(12, 2),
    avg_report_tat_minutes NUMERIC(12, 2),
    p50_report_tat_minutes NUMERIC(12, 2),
    p75_report_tat_minutes NUMERIC(12, 2),
    p90_report_tat_minutes NUMERIC(12, 2),
    within_sla_count INTEGER NOT NULL DEFAULT 0,
    outside_sla_count INTEGER NOT NULL DEFAULT 0,
    addendum_count INTEGER NOT NULL DEFAULT 0,
    procedure_weight_sum NUMERIC(14, 2),
    PRIMARY KEY (metric_date, site_id, modality_id, patient_class_id, study_id, equipment_id)
);

CREATE TABLE analytics.sla_rules (
    sla_rule_id SERIAL PRIMARY KEY,
    modality_id INTEGER REFERENCES analytics.dim_modality (modality_id),
    patient_class_id INTEGER REFERENCES analytics.dim_patient_class (patient_class_id),
    sla_minutes INTEGER NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true
);

-- -----------------------------------------------------------------------------
-- ETL
-- -----------------------------------------------------------------------------
CREATE TABLE etl.etl_runs (
    run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_name VARCHAR(120) NOT NULL,
    status VARCHAR(30) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,
    window_start TIMESTAMPTZ,
    window_end TIMESTAMPTZ,
    extracted_count INTEGER DEFAULT 0,
    inserted_count INTEGER DEFAULT 0,
    updated_count INTEGER DEFAULT 0,
    skipped_count INTEGER DEFAULT 0,
    error_message TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT ck_etl_runs_status CHECK (status IN ('RUNNING','SUCCESS','FAILED','PARTIAL'))
);

-- -----------------------------------------------------------------------------
-- Datos iniciales
-- -----------------------------------------------------------------------------
INSERT INTO analytics.dim_site (site_code, site_name)
VALUES
    ('PUNTA_PACIFICA', 'Punta Pacífica'),
    ('COSTA_DEL_ESTE', 'Costa del Este')
ON CONFLICT (site_code) DO NOTHING;

-- -----------------------------------------------------------------------------
-- Vista dashboard
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW analytics.vw_dashboard_daily AS
SELECT
    a.metric_date,
    s.site_name,
    m.modality_name,
    pc.patient_class_name,
    st.study_name,
    eq.equipment_name,
    a.performed_count,
    a.reported_count,
    a.scheduled_count,
    a.avg_agenda_wait_minutes,
    a.avg_report_tat_minutes,
    a.p50_report_tat_minutes,
    a.p75_report_tat_minutes,
    a.p90_report_tat_minutes,
    a.within_sla_count,
    a.outside_sla_count,
    a.addendum_count,
    a.procedure_weight_sum
FROM analytics.agg_daily_operations a
JOIN analytics.dim_site s ON s.site_id = a.site_id
LEFT JOIN analytics.dim_modality m ON m.modality_id = a.modality_id
LEFT JOIN analytics.dim_patient_class pc ON pc.patient_class_id = a.patient_class_id
LEFT JOIN analytics.dim_study st ON st.study_id = a.study_id
LEFT JOIN analytics.dim_equipment eq ON eq.equipment_id = a.equipment_id;

-- -----------------------------------------------------------------------------
-- Marcar versión Alembic (para que "alembic upgrade head" no re-ejecute 001/002)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

INSERT INTO public.alembic_version (version_num)
VALUES ('002')
ON CONFLICT (version_num) DO NOTHING;

-- -----------------------------------------------------------------------------
-- Fin — Datos iniciales: ejecute seed_data_postgres15.sql en pgAdmin
--         (o en el servidor: python -m scripts.seed)
-- -----------------------------------------------------------------------------
