"""Fragmentos SQL reutilizables para Unidades Ejecutoras CSS (Oracle)."""

from __future__ import annotations

# Expresiones CASE compartidas — misma lógica que docs/sql/*.sql
UE_COD_EXPR = """
CASE
  WHEN ost2.org_structure_key IN (4740, 4840) THEN 4740
  WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 4841
  WHEN ost2.org_structure_key IN (5480, 5520) THEN 5480
  ELSE ost2.org_structure_key
END
"""

UE_NAME_EXPR = """
CASE
  WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
  WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
  WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
  WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
  WHEN ost2.org_structure_key = 4492 THEN 'Policlínica Manuel Maria Valdes'
  WHEN ost2.org_structure_key = 4560 THEN 'ULAPS Portobelo'
  ELSE ost2.description
END
"""

# Clasificación de turno por hora de realización (site_m_tipohorario devuelve
# valores no normalizables → UNKNOWN, por eso se calcula directo de la hora):
#   Mañana  07:00–14:59  MORNING
#   Tarde   15:00–22:59  AFTERNOON
#   Noche   23:00–06:59  NIGHT
SHIFT_LABEL_EXPR = """
CASE
  WHEN TO_NUMBER(TO_CHAR(swl.performed_date, 'HH24')) BETWEEN 7 AND 14 THEN 'MORNING'
  WHEN TO_NUMBER(TO_CHAR(swl.performed_date, 'HH24')) BETWEEN 15 AND 22 THEN 'AFTERNOON'
  ELSE 'NIGHT'
END
"""

EXECUTING_UNITS_SQL = f"""
SELECT DISTINCT
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  ost2.province AS province,
  ost2.city AS city
FROM org_structure ost
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
ORDER BY u_ejecutora
"""

MONTHLY_SNAPSHOT_SQL = f"""
SELECT
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  COUNT(DISTINCT mod.modality_key) AS active_equipment_count,
  COUNT(DISTINCT tech_p.person_key) AS active_technologist_count,
  COUNT(DISTINCT rad_p.person_key) AS active_radiologist_count
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN pps pps ON pps.pps_key = swl.pps_key
LEFT JOIN modality mod ON mod.modality_key = pps.modality_key
LEFT JOIN pps_person_reference ppsp
  ON swl.pps_key = ppsp.pps_key AND ppsp.person_reference_type_key = 8
LEFT JOIN resource_id tech_rid ON tech_rid.resource_id_key = ppsp.resource_id_key
LEFT JOIN person tech_p ON tech_p.person_key = tech_rid.person_key
LEFT JOIN PAN_REPORT_MAX_VERSION repv ON swl.report_key = repv.report_key
LEFT JOIN report rep
  ON repv.report_key = rep.report_key AND repv.max_version = rep.version
LEFT JOIN resource_id rad_rid ON rep.approved_by_resource_id_key = rad_rid.resource_id_key
LEFT JOIN person rad_p ON rad_p.person_key = rad_rid.person_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  {{modality_filter}}
GROUP BY
  {UE_COD_EXPR},
  {UE_NAME_EXPR}
"""

SHIFT_PRODUCTION_SQL = f"""
SELECT
  TRUNC(swl.performed_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  {SHIFT_LABEL_EXPR} AS shift_label,
  site_m_tipomodalidad(
    SUBSTR(swl.modality_type, 1, 2),
    UPPER(spsc.description)
  ) AS modality_name,
  SUBSTR(swl.modality_type, 1, 2) AS modality_code,
  COUNT(DISTINCT swl.pps_key) AS performed_count,
  COUNT(DISTINCT CASE WHEN swl.status_key = 160 THEN swl.pps_key END) AS reported_count,
  SUM(NVL(lev.value_number, 0)) AS points_sum,
  COUNT(DISTINCT mod.modality_key) AS active_equipment_count,
  COUNT(DISTINCT tech_p.person_key) AS active_technologist_count,
  COUNT(DISTINCT CASE WHEN swl.status_key = 160 THEN rad_p.person_key END) AS active_radiologist_count
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN sps_code spsc ON spsc.sps_code_key = swl.sps_code_key
INNER JOIN pps pps ON pps.pps_key = swl.pps_key
LEFT JOIN modality mod ON mod.modality_key = pps.modality_key
LEFT JOIN lookup_extension_val lev
  ON lev.lookup_extension_def_key = 1901
 AND pps.pps_code_key = lev.reference_table_pk
LEFT JOIN pps_person_reference ppsp
  ON swl.pps_key = ppsp.pps_key AND ppsp.person_reference_type_key = 8
LEFT JOIN resource_id tech_rid ON tech_rid.resource_id_key = ppsp.resource_id_key
LEFT JOIN person tech_p ON tech_p.person_key = tech_rid.person_key
LEFT JOIN PAN_REPORT_MAX_VERSION repv ON swl.report_key = repv.report_key
LEFT JOIN report rep
  ON repv.report_key = rep.report_key AND repv.max_version = rep.version
LEFT JOIN resource_id rad_rid ON rep.approved_by_resource_id_key = rad_rid.resource_id_key
LEFT JOIN person rad_p ON rad_p.person_key = rad_rid.person_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  {{modality_filter}}
GROUP BY
  TRUNC(swl.performed_date, 'MM'),
  {UE_COD_EXPR},
  {UE_NAME_EXPR},
  {SHIFT_LABEL_EXPR},
  site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(spsc.description)),
  SUBSTR(swl.modality_type, 1, 2)
"""
