"""Consultas Oracle para agregados del informe CSS."""

from __future__ import annotations

from app.etl.capacity_sql import UE_COD_EXPR, UE_NAME_EXPR

# Expresiones de bandas IA Lunit (umbral 45, alineado con docs/sql/Comparación *.sql)
def _safe_numeric_col(col: str) -> str:
    return f"CASE WHEN REGEXP_LIKE(TRIM(TO_CHAR({col})), '^[0-9]+(\\.[0-9]+)?$') THEN TO_NUMBER(TRIM(TO_CHAR({col}))) END"


_LUNIT_SCORE_BAND = """
CASE
  WHEN {col} IS NULL THEN 'Sin IA'
  WHEN {safe} BETWEEN 0 AND 45 THEN '0-45'
  WHEN {safe} > 45 THEN 'Mayor de 45'
  ELSE 'Sin IA'
END
"""

_DENSIDAD_BAND = """
CASE
  WHEN spps.densidad_mama_ia IS NULL THEN 'Sin IA'
  ELSE TRIM(TO_CHAR(spps.densidad_mama_ia))
END
"""

_TB_RISK_BAND = f"""
CASE
  WHEN spps.analisis_tb_ia IS NULL THEN 'Sin IA'
  WHEN {_safe_numeric_col("spps.analisis_tb_ia")} > 45 THEN 'Alto (>45)'
  ELSE 'Normal (≤45)'
END
"""

_TB_HIGH_RISK_COUNT = (
    f"SUM(CASE WHEN {_safe_numeric_col('spps.analisis_tb_ia')} > 45 THEN 1 ELSE 0 END)"
)

_CHEST_TORAX_FILTER = """
AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) LIKE 'Radiolog%'
AND (
  UPPER(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) LIKE '%TÓRAX%'
  OR UPPER(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) LIKE '%TORAX%'
  OR UPPER(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) LIKE 'RX%'
)
"""


def _score_band(col: str) -> str:
    safe = _safe_numeric_col(col)
    return _LUNIT_SCORE_BAND.format(col=col, safe=safe)


def _lunit_bands_union(program: str, modality_filter: str, extra_filter: str, band_specs: list[tuple[str, str]]) -> str:
    """Genera UNION ALL de agregados por tipo de banda (program MAMAS|CHEST)."""
    parts: list[str] = []
    for band_type, band_expr in band_specs:
        parts.append(
            f"""
SELECT
  TRUNC(swl.performed_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  '{program}' AS program,
  '{band_type}' AS band_type,
  {band_expr} AS band_label,
  COUNT(swl.pps_key) AS performed_count,
  SUM(CASE WHEN swl.status_key = 160 THEN 1 ELSE 0 END) AS reported_count,
  ROUND(AVG(CASE WHEN vrt.approved_date IS NOT NULL THEN vrt.approved_date - swl.performed_date END), 2) AS avg_report_days,
  {_TB_HIGH_RISK_COUNT} AS high_risk_count
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN site_pps spps ON spps.pps_key = swl.pps_key
LEFT JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  {modality_filter}
  {extra_filter}
GROUP BY
  TRUNC(swl.performed_date, 'MM'),
  {UE_COD_EXPR},
  {UE_NAME_EXPR},
  {band_expr}
"""
        )
    return "\nUNION ALL\n".join(parts)


LUNIT_MAMAS_BANDS_SQL = _lunit_bands_union(
    "MAMAS",
    "AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) = 'Mamografía'",
    "",
    [
        ("lunit", _score_band("spps.RESULTADO_IA")),
        ("densidad", _DENSIDAD_BAND),
    ],
)

LUNIT_CHEST_BANDS_SQL = _lunit_bands_union(
    "CHEST",
    "",
    _CHEST_TORAX_FILTER,
    [
        ("lunit", _score_band("spps.RESULTADO_IA")),
        ("fibrosis", _score_band("spps.FIBROSIS_IA")),
        ("nodulos", _score_band("spps.NODULOS_IA")),
        ("tb", _TB_RISK_BAND),
    ],
)

BIRADS_MAMMOGRAPHY_SQL = f"""
SELECT
  TRUNC(swl.performed_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  b.code AS birads_code,
  b.description AS birads_description,
  COUNT(swl.pps_key) AS study_count,
  SUM(CASE WHEN swl.status_key = 160 THEN 1 ELSE 0 END) AS reported_count
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN sps_code spsc ON swl.sps_code_key = spsc.sps_code_key
INNER JOIN pps ON swl.pps_key = pps.pps_key
INNER JOIN birads b ON b.birads_key = pps.birads_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(spsc.description)) = 'Mamografía'
  AND b.code IS NOT NULL
GROUP BY
  TRUNC(swl.performed_date, 'MM'),
  {UE_COD_EXPR},
  {UE_NAME_EXPR},
  b.code,
  b.description
"""

POINTS_MONTHLY_SQL = f"""
SELECT
  TRUNC(vr2.approved_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  TO_CHAR(perd.person_key) AS person_key,
  SUBSTR(perd.person_key, -4) AS rad_code,
  TRIM(perd.first_name || ' ' || perd.last_name) AS radiologist_name,
  COUNT(swl.pps_key) AS study_count,
  SUM(lev.value_number) AS points_sum
FROM site_worklist swl
INNER JOIN vwreportingtime160 vr2 ON swl.site_worklist_key = vr2.site_worklist_key
INNER JOIN pps pps ON pps.pps_key = swl.pps_key
INNER JOIN lookup_extension_val lev ON (
  lev.lookup_extension_def_key = 1901
  AND pps.pps_code_key = lev.reference_table_pk
)
INNER JOIN PAN_REPORT_MAX_VERSION repv ON swl.report_key = repv.report_key
INNER JOIN report rep ON repv.report_key = rep.report_key AND repv.max_version = rep.version
INNER JOIN resource_id rid ON rep.approved_by_resource_id_key = rid.resource_id_key
INNER JOIN person perd ON rid.person_key = perd.person_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE swl.status_key = 160
  AND vr2.approved_date >= :window_start
  AND vr2.approved_date < :window_end
GROUP BY
  TRUNC(vr2.approved_date, 'MM'),
  {UE_COD_EXPR},
  {UE_NAME_EXPR},
  TO_CHAR(perd.person_key),
  SUBSTR(perd.person_key, -4),
  TRIM(perd.first_name || ' ' || perd.last_name)
"""

MAMMOGRAPHY_TIMING_SQL = f"""
SELECT
  TRUNC(sps.scheduled_on_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  'Agenda' AS timing_type,
  AVG(swl.scheduled_date - sps.scheduled_on_date) AS avg_days,
  COUNT(*) AS sample_count
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN sps ON sps.sps_id = swl.sps_id
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE sps.scheduled_on_date >= :window_start
  AND sps.scheduled_on_date < :window_end
  AND swl.scheduled_date >= sps.scheduled_on_date
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) = 'Mamografía'
GROUP BY TRUNC(sps.scheduled_on_date, 'MM'), {UE_COD_EXPR}, {UE_NAME_EXPR}

UNION ALL

SELECT
  TRUNC(vrt.approved_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  'Informe' AS timing_type,
  AVG(vrt.approved_date - swl.performed_date) AS avg_days,
  COUNT(*) AS sample_count
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE vrt.approved_date >= :window_start
  AND vrt.approved_date < :window_end
  AND swl.status_key = 160
  AND vrt.approved_date - swl.performed_date <= 360
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) = 'Mamografía'
GROUP BY TRUNC(vrt.approved_date, 'MM'), {UE_COD_EXPR}, {UE_NAME_EXPR}

UNION ALL

SELECT
  TRUNC(vrt.approved_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  'Total' AS timing_type,
  AVG(vrt.approved_date - sps.scheduled_on_date) AS avg_days,
  COUNT(*) AS sample_count
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN sps ON sps.sps_id = swl.sps_id
INNER JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE vrt.approved_date >= :window_start
  AND vrt.approved_date < :window_end
  AND swl.status_key = 160
  AND vrt.approved_date - swl.performed_date <= 360
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) = 'Mamografía'
GROUP BY TRUNC(vrt.approved_date, 'MM'), {UE_COD_EXPR}, {UE_NAME_EXPR}

UNION ALL

SELECT
  TRUNC(swl.performed_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  'Productividad' AS timing_type,
  NULL AS avg_days,
  COUNT(swl.pps_key) AS sample_count
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  AND swl.status_key > 90
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) = 'Mamografía'
GROUP BY TRUNC(swl.performed_date, 'MM'), {UE_COD_EXPR}, {UE_NAME_EXPR}
"""

RFM_PROCEDURE_SQL = f"""
WITH lev_unico AS (
    SELECT lev.reference_table_pk, MAX(lev.value_number) AS value_number
    FROM lookup_extension_val lev
    WHERE lev.lookup_extension_def_key = 1901
    GROUP BY lev.reference_table_pk
),
base_rfm AS (
    SELECT
        {UE_COD_EXPR} AS cod_ejecutora,
        {UE_NAME_EXPR} AS u_ejecutora,
        spsc.code AS procedure_code,
        pps.description AS procedure_name,
        MAX(swl.performed_date) AS last_order_date,
        COUNT(*) AS order_count,
        SUM(NVL(levu.value_number, 0)) AS points_sum
    FROM site_worklist swl
    INNER JOIN pps pps ON pps.pps_key = swl.pps_key
    INNER JOIN sps_code spsc ON spsc.sps_code_key = pps.pps_code_key
    LEFT JOIN lev_unico levu ON levu.reference_table_pk = pps.pps_code_key
    INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
    INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
    WHERE swl.status_key > 90
      AND swl.performed_date >= :window_start
      AND swl.performed_date < :window_end
    GROUP BY {UE_COD_EXPR}, {UE_NAME_EXPR}, spsc.code, pps.description
),
rfm_scored AS (
    SELECT
        cod_ejecutora,
        u_ejecutora,
        procedure_code,
        procedure_name,
        last_order_date,
        order_count,
        points_sum,
        6 - NTILE(5) OVER (
            PARTITION BY cod_ejecutora
            ORDER BY TRUNC(:as_of_date) - TRUNC(last_order_date)
        ) AS r_score,
        NTILE(5) OVER (PARTITION BY cod_ejecutora ORDER BY order_count) AS f_score,
        NTILE(5) OVER (PARTITION BY cod_ejecutora ORDER BY points_sum) AS m_score
    FROM base_rfm
)
SELECT
    cod_ejecutora,
    u_ejecutora,
    procedure_code,
    procedure_name,
    last_order_date,
    order_count,
    points_sum,
    r_score,
    f_score,
    m_score,
    ROUND(((r_score + f_score + m_score) / 15) * 100, 2) AS combined_score,
    TO_CHAR(r_score) || TO_CHAR(f_score) || TO_CHAR(m_score) AS rfm_code
FROM rfm_scored
"""

RFM_RADIOLOGIST_SQL = f"""
SELECT
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  TO_CHAR(perd.person_key) AS person_key,
  SUBSTR(perd.person_key, -4) AS rad_code,
  TRIM(perd.first_name || ' ' || perd.last_name) AS radiologist_name,
  MAX(vr2.approved_date) AS last_report_date,
  COUNT(swl.pps_key) AS study_count,
  SUM(NVL(lev.value_number, 0)) AS points_sum
FROM site_worklist swl
INNER JOIN vwreportingtime160 vr2 ON swl.site_worklist_key = vr2.site_worklist_key
INNER JOIN pps pps ON pps.pps_key = swl.pps_key
INNER JOIN lookup_extension_val lev ON (
  lev.lookup_extension_def_key = 1901
  AND pps.pps_code_key = lev.reference_table_pk
)
INNER JOIN PAN_REPORT_MAX_VERSION repv ON swl.report_key = repv.report_key
INNER JOIN report rep ON repv.report_key = rep.report_key AND repv.max_version = rep.version
INNER JOIN resource_id rid ON rep.approved_by_resource_id_key = rid.resource_id_key
INNER JOIN person perd ON rid.person_key = perd.person_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE swl.status_key = 160
  AND vr2.approved_date >= :window_start
  AND vr2.approved_date < :window_end
GROUP BY
  {UE_COD_EXPR},
  {UE_NAME_EXPR},
  TO_CHAR(perd.person_key),
  SUBSTR(perd.person_key, -4),
  TRIM(perd.first_name || ' ' || perd.last_name)
"""

LUNIT_MAMMOGRAPHY_SQL = f"""
SELECT
  TRUNC(swl.performed_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  CASE
    WHEN spps.RESULTADO_IA BETWEEN 0 AND 45 THEN '0-45'
    WHEN spps.RESULTADO_IA IS NULL THEN 'Sin IA'
    ELSE 'Mayor de 45'
  END AS priority_band,
  COUNT(swl.pps_key) AS performed_count,
  SUM(CASE WHEN swl.status_key = 160 THEN 1 ELSE 0 END) AS reported_count,
  ROUND(AVG(CASE WHEN vrt.approved_date IS NOT NULL THEN vrt.approved_date - swl.performed_date END), 2) AS avg_report_days
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN site_pps spps ON spps.pps_key = swl.pps_key
LEFT JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) = 'Mamografía'
GROUP BY
  TRUNC(swl.performed_date, 'MM'),
  {UE_COD_EXPR},
  {UE_NAME_EXPR},
  CASE
    WHEN spps.RESULTADO_IA BETWEEN 0 AND 45 THEN '0-45'
    WHEN spps.RESULTADO_IA IS NULL THEN 'Sin IA'
    ELSE 'Mayor de 45'
  END
"""

LUNIT_CHEST_SQL = f"""
SELECT
  TRUNC(swl.performed_date, 'MM') AS metric_month,
  {UE_COD_EXPR} AS cod_ejecutora,
  {UE_NAME_EXPR} AS u_ejecutora,
  CASE
    WHEN spps.analisis_tb_ia > 45 THEN 'TB alto riesgo'
    WHEN spps.NODULOS_IA > 45 OR spps.FIBROSIS_IA > 45 THEN 'Nódulos/Fibrosis'
    ELSE 'Bajo riesgo'
  END AS priority_band,
  COUNT(swl.pps_key) AS performed_count,
  SUM(CASE WHEN swl.status_key = 160 THEN 1 ELSE 0 END) AS reported_count,
  SUM(CASE WHEN spps.analisis_tb_ia > 45 THEN 1 ELSE 0 END) AS high_risk_count
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN site_pps spps ON spps.pps_key = swl.pps_key
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE swl.status_key > 90
  AND swl.performed_date >= :window_start
  AND swl.performed_date < :window_end
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type, 1, 2), UPPER(rpc.description)) LIKE 'Radiolog%'
  AND (
    UPPER(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) LIKE '%TÓRAX%'
    OR UPPER(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) LIKE '%TORAX%'
    OR UPPER(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) LIKE 'RX%'
  )
GROUP BY
  TRUNC(swl.performed_date, 'MM'),
  {UE_COD_EXPR},
  {UE_NAME_EXPR},
  CASE
    WHEN spps.analisis_tb_ia > 45 THEN 'TB alto riesgo'
    WHEN spps.NODULOS_IA > 45 OR spps.FIBROSIS_IA > 45 THEN 'Nódulos/Fibrosis'
    ELSE 'Bajo riesgo'
  END
"""
