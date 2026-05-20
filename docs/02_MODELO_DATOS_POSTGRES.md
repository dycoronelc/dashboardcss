# 02 — Modelo de Datos PostgreSQL

## Objetivo del modelo
Recibir información operativa desde Oracle/RIS para análisis radiológico sin almacenar datos personales de pacientes. El modelo combina dimensiones, hechos desidentificados y agregados diarios/mensuales.

## Extensiones recomendadas
```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;
```

## Esquemas
```sql
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS etl;
```

## Catálogos
```sql
CREATE TABLE analytics.dim_site (
  site_id smallserial PRIMARY KEY,
  site_code varchar(50) UNIQUE NOT NULL,
  site_name varchar(120) NOT NULL,
  is_active boolean NOT NULL DEFAULT true
);

INSERT INTO analytics.dim_site (site_code, site_name)
VALUES ('PUNTA_PACIFICA', 'Punta Pacífica'), ('COSTA_DEL_ESTE', 'Costa del Este')
ON CONFLICT DO NOTHING;

CREATE TABLE analytics.dim_modality (
  modality_id serial PRIMARY KEY,
  modality_code varchar(20) UNIQUE NOT NULL,
  modality_name varchar(120) NOT NULL,
  is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE analytics.dim_patient_class (
  patient_class_id serial PRIMARY KEY,
  source_key varchar(50) UNIQUE,
  patient_class_name varchar(120) NOT NULL
);

CREATE TABLE analytics.dim_status (
  status_id serial PRIMARY KEY,
  source_status_key integer UNIQUE NOT NULL,
  status_name varchar(120) NOT NULL,
  status_group varchar(60) NOT NULL
);

CREATE TABLE analytics.dim_study (
  study_id serial PRIMARY KEY,
  source_rp_code_key varchar(80) UNIQUE,
  study_code varchar(80),
  study_name varchar(250) NOT NULL,
  modality_id integer REFERENCES analytics.dim_modality(modality_id),
  normalized_group varchar(120),
  is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE analytics.dim_equipment (
  equipment_id serial PRIMARY KEY,
  source_modality_key varchar(80) UNIQUE,
  equipment_code varchar(80),
  equipment_name varchar(180),
  site_id smallint REFERENCES analytics.dim_site(site_id),
  modality_id integer REFERENCES analytics.dim_modality(modality_id),
  is_active boolean NOT NULL DEFAULT true
);

CREATE TABLE analytics.dim_staff (
  staff_id serial PRIMARY KEY,
  source_person_key_hash char(64) UNIQUE NOT NULL,
  staff_code varchar(40),
  display_name varchar(160),
  staff_type varchar(30) NOT NULL CHECK (staff_type IN ('RADIOLOGIST','TECHNOLOGIST','OTHER')),
  is_active boolean NOT NULL DEFAULT true
);
```

> Nota: `dim_staff.display_name` puede contener nombre de personal clínico interno si el hospital lo autoriza. No debe usarse para pacientes. Si se requiere máxima privacidad, reemplazar por alias: `Radiólogo 001`, `Técnico 001`.

## Hecho desidentificado de estudios
No contiene nombre, cédula, identificación, número de expediente ni claves directas de paciente.

```sql
CREATE TABLE analytics.fact_imaging_study (
  fact_id bigserial PRIMARY KEY,
  source_site_worklist_key varchar(100) UNIQUE NOT NULL,
  source_pps_key varchar(100),
  site_id smallint NOT NULL REFERENCES analytics.dim_site(site_id),
  modality_id integer REFERENCES analytics.dim_modality(modality_id),
  study_id integer REFERENCES analytics.dim_study(study_id),
  patient_class_id integer REFERENCES analytics.dim_patient_class(patient_class_id),
  status_id integer REFERENCES analytics.dim_status(status_id),
  equipment_id integer REFERENCES analytics.dim_equipment(equipment_id),
  radiologist_id integer REFERENCES analytics.dim_staff(staff_id),
  technologist_id integer REFERENCES analytics.dim_staff(staff_id),

  scheduled_on_at timestamptz,
  scheduled_for_at timestamptz,
  performed_at timestamptz,
  approved_at timestamptz,
  last_report_version integer,
  has_addendum boolean NOT NULL DEFAULT false,
  addendum_count integer NOT NULL DEFAULT 0,

  agenda_wait_minutes integer,
  report_turnaround_minutes integer,
  same_day_report boolean,
  within_sla boolean,
  sla_minutes integer,

  procedure_weight numeric(10,2),
  updated_from_source_at timestamptz,
  loaded_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ix_fact_performed_at ON analytics.fact_imaging_study (performed_at);
CREATE INDEX ix_fact_approved_at ON analytics.fact_imaging_study (approved_at);
CREATE INDEX ix_fact_site_modality_date ON analytics.fact_imaging_study (site_id, modality_id, performed_at);
CREATE INDEX ix_fact_status ON analytics.fact_imaging_study (status_id);
```

## Agregados diarios recomendados
```sql
CREATE TABLE analytics.agg_daily_operations (
  metric_date date NOT NULL,
  site_id smallint NOT NULL REFERENCES analytics.dim_site(site_id),
  modality_id integer REFERENCES analytics.dim_modality(modality_id),
  patient_class_id integer REFERENCES analytics.dim_patient_class(patient_class_id),
  study_id integer REFERENCES analytics.dim_study(study_id),
  equipment_id integer REFERENCES analytics.dim_equipment(equipment_id),
  performed_count integer NOT NULL DEFAULT 0,
  reported_count integer NOT NULL DEFAULT 0,
  scheduled_count integer NOT NULL DEFAULT 0,
  unique_patient_day_count integer,
  avg_agenda_wait_minutes numeric(12,2),
  avg_report_tat_minutes numeric(12,2),
  p50_report_tat_minutes numeric(12,2),
  p75_report_tat_minutes numeric(12,2),
  p90_report_tat_minutes numeric(12,2),
  within_sla_count integer NOT NULL DEFAULT 0,
  outside_sla_count integer NOT NULL DEFAULT 0,
  addendum_count integer NOT NULL DEFAULT 0,
  procedure_weight_sum numeric(14,2),
  PRIMARY KEY (metric_date, site_id, modality_id, patient_class_id, study_id, equipment_id)
);
```

## Seguridad y usuarios
```sql
CREATE TABLE auth.users (
  user_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email citext UNIQUE NOT NULL,
  full_name varchar(160) NOT NULL,
  password_hash text NOT NULL,
  role varchar(40) NOT NULL CHECK (role IN ('admin','radiologia_manager','viewer')),
  is_active boolean NOT NULL DEFAULT true,
  must_change_password boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE auth.user_sessions (
  session_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(user_id) ON DELETE CASCADE,
  token_hash char(64) NOT NULL UNIQUE,
  issued_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  user_agent text,
  ip_address inet
);

CREATE UNIQUE INDEX ux_one_active_session_per_user
ON auth.user_sessions(user_id)
WHERE revoked_at IS NULL;

CREATE TABLE auth.password_reset_tokens (
  reset_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(user_id) ON DELETE CASCADE,
  token_hash char(64) NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  used_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
```

## Auditoría ETL
```sql
CREATE TABLE etl.etl_runs (
  run_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_name varchar(120) NOT NULL,
  status varchar(30) NOT NULL CHECK (status IN ('RUNNING','SUCCESS','FAILED','PARTIAL')),
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  window_start timestamptz,
  window_end timestamptz,
  extracted_count integer DEFAULT 0,
  inserted_count integer DEFAULT 0,
  updated_count integer DEFAULT 0,
  skipped_count integer DEFAULT 0,
  error_message text,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);
```

## Vista agregada para dashboard
```sql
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
```
