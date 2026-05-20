# 03 — ETL Oracle/RIS a PostgreSQL

## Objetivo
Ejecutar una carga nocturna desde Oracle/RIS hacia PostgreSQL Analytics, considerando que los estudios pueden cambiar de estado, recibir adendas, cambiar de radiólogo/técnico o corregir fechas.

## Estrategia recomendada
### 1. Carga incremental con ventana móvil
- Ejecutar todas las noches, por ejemplo 1:00 a.m. hora Panamá.
- Reprocesar los últimos `ETL_LOOKBACK_DAYS`, recomendado 45 a 90 días.
- Para períodos históricos cerrados, ejecutar cargas mensuales de reconciliación.
- Usar `MERGE/UPSERT` en PostgreSQL por `source_site_worklist_key`.

### 2. Sin datos personales
En la extracción desde Oracle:
- No seleccionar `patient_name`.
- No seleccionar identificación/cédula.
- No seleccionar número de expediente.
- No almacenar `patient_person_key` en claro.
- Si se necesita conteo de pacientes únicos por día, calcularlo en Oracle o usar hash irreversible con sal rotada y no exponerlo en frontend. Preferible: calcular conteo agregado en query y no cargar identificadores.

### 3. Dos niveles de carga
- **Nivel fact:** `fact_imaging_study` sin PHI, una fila por estudio/procedimiento.
- **Nivel aggregate:** `agg_daily_operations`, usado por el dashboard para rendimiento.

## Query base adaptada conceptualmente
Los queries existentes extraen datos generales, radiólogos, técnicos, equipos, productividad y tiempos. Para Pacífica Salud deben adaptarse a:
- Dos sedes: Punta Pacífica y Costa del Este.
- Exclusión absoluta de nombre/cédula de paciente.
- Validación de modalidades excluidas: `IO`, `PX`, `OT`, `RT`, `PT` según decisión del hospital.
- Uso de `performed_date` para realizados.
- Uso de `approved_date` para informados.
- Uso de `scheduled_on_date` y `scheduled_date` para espera de agenda.

## Extractor fact_imaging_study — ejemplo
```sql
SELECT
  swl.site_worklist_key AS source_site_worklist_key,
  swl.pps_key AS source_pps_key,
  CASE
    WHEN UPPER(ost2.description) LIKE '%COSTA%' THEN 'COSTA_DEL_ESTE'
    ELSE 'PUNTA_PACIFICA'
  END AS site_code,
  SUBSTR(swl.modality_type,1,2) AS modality_code,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modality_name,
  rpc.rp_code_key AS source_rp_code_key,
  rpc.description AS study_name,
  pc.patient_class_key AS source_patient_class_key,
  pc.description AS patient_class_name,
  swl.status_key AS source_status_key,
  swl.scheduled_date AS scheduled_for_at,
  sps.scheduled_on_date AS scheduled_on_at,
  swl.performed_date AS performed_at,
  vrt.approved_date AS approved_at,
  mod.modality_key AS source_modality_key,
  mod.code AS equipment_code,
  mod.description AS equipment_name,
  rep.version AS report_version,
  CASE WHEN rep.version > 1 THEN 1 ELSE 0 END AS has_addendum,
  NULL AS radiologist_source_person_key,
  NULL AS radiologist_display_name,
  NULL AS technologist_source_person_key,
  NULL AS technologist_display_name,
  lev.value_number AS procedure_weight
FROM site_worklist swl
JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
JOIN visit vis ON swl.visit_key = vis.visit_key
JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
LEFT JOIN sps ON sps.sps_id = swl.sps_id
LEFT JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
LEFT JOIN pps ON pps.pps_key = swl.pps_key
LEFT JOIN modality mod ON mod.modality_key = pps.modality_key
LEFT JOIN lookup_extension_val lev
  ON lev.lookup_extension_def_key = 1901
 AND pps.pps_code_key = lev.reference_table_pk
LEFT JOIN report rep ON rep.report_key = swl.report_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX')
```

## Extracción de radiólogo/técnico
Se puede extraer información de personal clínico interno, no pacientes. Recomendación:
- Guardar `source_person_key_hash = sha256(secret_salt + person_key)`.
- Guardar `display_name` solo si autorizado por el hospital.
- Permitir configuración `ANONYMIZE_STAFF=true` para mostrar `Radiólogo 001`.

## Transformaciones
```python
def calculate_minutes(start, end):
    if not start or not end:
        return None
    minutes = int((end - start).total_seconds() / 60)
    return minutes if minutes >= 0 else None

agenda_wait_minutes = calculate_minutes(scheduled_on_at, scheduled_for_at)
report_turnaround_minutes = calculate_minutes(performed_at, approved_at)
same_day_report = performed_at.date() == approved_at.date() if performed_at and approved_at else None
within_sla = report_turnaround_minutes <= sla_minutes if report_turnaround_minutes is not None else None
```

## SLA inicial configurable
Crear tabla `analytics.sla_rules`:
```sql
CREATE TABLE analytics.sla_rules (
  sla_rule_id serial PRIMARY KEY,
  modality_id integer REFERENCES analytics.dim_modality(modality_id),
  patient_class_id integer REFERENCES analytics.dim_patient_class(patient_class_id),
  sla_minutes integer NOT NULL,
  is_active boolean NOT NULL DEFAULT true
);
```

Valores iniciales sugeridos hasta validación:
- Rayos X: 24 horas.
- CT/MR/US/Mammo: 48 horas.
- Urgencias: 6 a 12 horas según operación.

## Carga UPSERT
```sql
INSERT INTO analytics.fact_imaging_study (...)
VALUES (...)
ON CONFLICT (source_site_worklist_key)
DO UPDATE SET
  status_id = EXCLUDED.status_id,
  radiologist_id = EXCLUDED.radiologist_id,
  technologist_id = EXCLUDED.technologist_id,
  approved_at = EXCLUDED.approved_at,
  last_report_version = EXCLUDED.last_report_version,
  has_addendum = EXCLUDED.has_addendum,
  addendum_count = EXCLUDED.addendum_count,
  report_turnaround_minutes = EXCLUDED.report_turnaround_minutes,
  within_sla = EXCLUDED.within_sla,
  updated_from_source_at = now(),
  updated_at = now();
```

## Regeneración de agregados
Después de cargar hechos de la ventana:
1. Borrar agregados de `metric_date` entre `window_start::date` y `window_end::date`.
2. Insertar agregados recalculados desde `fact_imaging_study`.

```sql
DELETE FROM analytics.agg_daily_operations
WHERE metric_date BETWEEN :start_date AND :end_date;

INSERT INTO analytics.agg_daily_operations (...)
SELECT
  performed_at::date AS metric_date,
  site_id,
  modality_id,
  patient_class_id,
  study_id,
  equipment_id,
  COUNT(*) FILTER (WHERE performed_at IS NOT NULL),
  COUNT(*) FILTER (WHERE approved_at IS NOT NULL),
  COUNT(*) FILTER (WHERE scheduled_for_at IS NOT NULL),
  NULL,
  AVG(agenda_wait_minutes),
  AVG(report_turnaround_minutes),
  percentile_cont(0.5) WITHIN GROUP (ORDER BY report_turnaround_minutes),
  percentile_cont(0.75) WITHIN GROUP (ORDER BY report_turnaround_minutes),
  percentile_cont(0.90) WITHIN GROUP (ORDER BY report_turnaround_minutes),
  COUNT(*) FILTER (WHERE within_sla IS TRUE),
  COUNT(*) FILTER (WHERE within_sla IS FALSE),
  SUM(addendum_count),
  SUM(procedure_weight)
FROM analytics.fact_imaging_study
WHERE performed_at::date BETWEEN :start_date AND :end_date
GROUP BY 1,2,3,4,5,6;
```

## Validaciones de calidad
- Fechas negativas: `approved_at < performed_at`, enviar a tabla de errores y no usar en TAT.
- Estudios sin modalidad: cargar como `UNKNOWN`.
- Sede desconocida: cargar como `UNKNOWN` solo en staging y alertar.
- Cambios de estado: verificar conteos por estado antes/después.
- Diferencias mayores a umbral contra Oracle: marcar corrida `PARTIAL` o `FAILED`.

## Scheduling
Opciones:
1. Cron del servidor ejecutando `python -m app.etl.jobs nightly`.
2. APScheduler dentro de worker separado, no dentro del proceso web principal.
3. n8n como orquestador externo llamando endpoint interno protegido `/internal/etl/run`.

Recomendación: worker separado + cron o scheduler de infraestructura.
