"""Consultas Oracle — sin PHI de pacientes."""

from __future__ import annotations

import re

_MODALITY_CODE = re.compile(r"^[A-Z0-9]{1,4}$")

STUDIES_SQL_TEMPLATE = """
SELECT
  swl.site_worklist_key AS source_site_worklist_key,
  swl.pps_key AS source_pps_key,
  ost.description AS org_child_description,
  ost2.description AS org_parent_description,
  ost3.description AS org_grandparent_description,
  SUBSTR(swl.modality_type, 1, 2) AS modality_code,
  site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) AS modality_name,
  rpc.rp_code_key AS source_rp_code_key,
  rpc.description AS study_name,
  TO_CHAR(pc.patient_class_key) AS source_patient_class_key,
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
  CASE WHEN NVL(rep.version, 1) > 1 THEN 1 ELSE 0 END AS has_addendum,
  lev.value_number AS procedure_weight
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
LEFT JOIN org_structure ost3 ON ost2.parent_org_structure_key = ost3.org_structure_key
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
LEFT JOIN sps ON sps.sps_id = swl.sps_id
LEFT JOIN {reporting_view} vrt ON vrt.sps_id = swl.sps_id
LEFT JOIN pps ON pps.pps_key = swl.pps_key
LEFT JOIN modality mod ON mod.modality_key = pps.modality_key
LEFT JOIN lookup_extension_val lev
  ON lev.lookup_extension_def_key = 1901
 AND pps.pps_code_key = lev.reference_table_pk
LEFT JOIN report rep ON rep.report_key = swl.report_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  {patient_class_filter}
  {modality_filter}
"""

RADIOLOGISTS_SQL = """
SELECT
  swl.site_worklist_key AS source_site_worklist_key,
  TO_CHAR(perd.person_key) AS person_key,
  TRIM(perd.first_name || ' ' || perd.last_name) AS display_name
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
INNER JOIN PAN_REPORT_MAX_VERSION repv ON swl.report_key = repv.report_key
INNER JOIN report rep
  ON repv.report_key = rep.report_key AND repv.max_version = rep.version
INNER JOIN resource_id rid ON rep.approved_by_resource_id_key = rid.resource_id_key
INNER JOIN person perd ON rid.person_key = perd.person_key
WHERE swl.status_key = 160
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  AND rep.approved_by_resource_id_key IS NOT NULL
  {patient_class_filter}
  {modality_filter}
"""

TECHNOLOGISTS_SQL = """
SELECT
  swl.site_worklist_key AS source_site_worklist_key,
  TO_CHAR(perd.person_key) AS person_key,
  TRIM(perd.first_name || ' ' || perd.last_name) AS display_name
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
INNER JOIN pps_person_reference ppsp
  ON swl.pps_key = ppsp.pps_key AND ppsp.person_reference_type_key = 8
INNER JOIN resource_id rid ON rid.resource_id_key = ppsp.resource_id_key
INNER JOIN person perd ON rid.person_key = perd.person_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  {patient_class_filter}
  {modality_filter}
"""


def build_patient_class_filter(keys: list[int] | None) -> tuple[str, dict]:
    """Genera cláusula IN con bind parameters (:pc0, :pc1, …)."""
    if not keys:
        return "", {}
    placeholders: list[str] = []
    params: dict = {}
    for idx, key in enumerate(keys):
        if not isinstance(key, int) or key < 0:
            raise ValueError(f"patient_class_key no válido: {key!r}")
        pname = f"pc{idx}"
        placeholders.append(f":{pname}")
        params[pname] = key
    clause = f"AND pc.patient_class_key IN ({', '.join(placeholders)})"
    return clause, params


def build_modality_filter(excluded: set[str]) -> tuple[str, dict]:
    """Genera exclusiones de modalidad con bind parameters (:excl0, :excl1, …)."""
    if not excluded:
        return "", {}
    clauses: list[str] = []
    params: dict = {}
    for idx, code in enumerate(sorted(excluded)):
        normalized = code.strip().upper()
        if not _MODALITY_CODE.match(normalized):
            raise ValueError(f"Código de modalidad no válido: {code!r}")
        key = f"excl{idx}"
        clauses.append(f"SUBSTR(swl.modality_type, 1, 2) <> :{key}")
        params[key] = normalized
    return "AND " + " AND ".join(clauses), params


def _filter_fragments(
    excluded: set[str],
    patient_class_keys: list[int] | None,
) -> tuple[str, str, dict]:
    pc_filt, pc_params = build_patient_class_filter(patient_class_keys)
    mod_filt, mod_params = build_modality_filter(excluded)
    return pc_filt, mod_filt, {**pc_params, **mod_params}


def build_studies_sql(
    excluded: set[str],
    reporting_view: str,
    patient_class_keys: list[int] | None,
) -> tuple[str, dict]:
    """Devuelve SQL y bind parameters de filtros (valores nunca interpolados como literales)."""
    pc_filt, mod_filt, filter_params = _filter_fragments(excluded, patient_class_keys)
    sql = STUDIES_SQL_TEMPLATE.format(
        reporting_view=reporting_view,
        patient_class_filter=pc_filt,
        modality_filter=mod_filt,
    )
    return sql, filter_params


def build_radiologists_sql(
    excluded: set[str],
    patient_class_keys: list[int] | None,
) -> tuple[str, dict]:
    pc_filt, mod_filt, filter_params = _filter_fragments(excluded, patient_class_keys)
    sql = RADIOLOGISTS_SQL.format(patient_class_filter=pc_filt, modality_filter=mod_filt)
    return sql, filter_params


def build_technologists_sql(
    excluded: set[str],
    patient_class_keys: list[int] | None,
) -> tuple[str, dict]:
    pc_filt, mod_filt, filter_params = _filter_fragments(excluded, patient_class_keys)
    sql = TECHNOLOGISTS_SQL.format(patient_class_filter=pc_filt, modality_filter=mod_filt)
    return sql, filter_params
