SELECT
  to_char(vr2.approved_date,'MM') as Mes,
  SUBSTR(perd.person_key, -4) AS Code,
  perd.first_name || ' ' || perd.last_name AS Radiologo,
  count(swl.pps_key) as Estudios,
  SUM(lev.value_number) AS Puntos
FROM site_worklist swl
INNER JOIN vwreportingtime160 vr2 ON swl.site_worklist_key = vr2.site_worklist_key
INNER JOIN pps pps ON pps.pps_key = swl.pps_key
INNER JOIN lookup_extension_val lev ON (
  lev.lookup_extension_def_key = 1901 
  AND pps.pps_code_key = lev.reference_table_pk
)
INNER JOIN PAN_REPORT_MAX_VERSION repv ON swl.report_key = repv.report_key
INNER JOIN report rep ON (
  repv.report_key = rep.report_key 
  AND repv.max_version = rep.version
)
INNER JOIN resource_id rid ON rep.approved_by_resource_id_key = rid.resource_id_key
INNER JOIN person perd ON rid.person_key = perd.person_key
WHERE swl.status_key = 160
AND vr2.approved_date BETWEEN TO_DATE('01/01/2026','DD/MM/YYYY') AND TO_DATE('31/05/2026','DD/MM/YYYY')
GROUP BY
  to_char(vr2.approved_date,'MM'),
  SUBSTR(perd.person_key, -4),
  perd.first_name || ' ' || perd.last_name;