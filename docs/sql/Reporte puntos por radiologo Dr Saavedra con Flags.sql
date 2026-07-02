SELECT
  CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
  END AS u_ejecutora, 
  to_char(swl.performed_date,'YYYY') as Año,
  to_char(swl.performed_date,'MM') as Mes,
  site_m_tipohorario(swl.performed_date) as Horario,
  site_m_tipodia(swl.performed_date) as Dia,
  pc.description AS tipopaciente,
  ordp.description as Prioridad,
  wlf.name as Bandera,
  SUM(lev.value_number) AS Puntos
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
INNER JOIN orders ord ON ord.order_key = swl.order_key
INNER JOIN order_priority ordp ON ordp.PRIORITY_KEY = ord.PRIORITY_KEY
INNER JOIN requested_procedure reqp ON reqp.order_key = ord.order_key
INNER JOIN worklist_flag wlf ON wlf.worklist_flag_key = reqp.worklist_flagset
INNER JOIN pps pps ON pps.pps_key = swl.pps_key
INNER JOIN lookup_extension_val lev ON (
  lev.lookup_extension_def_key = 1901 
  AND pps.pps_code_key = lev.reference_table_pk
)
WHERE swl.status_key > 90
  AND swl.performed_date BETWEEN TO_DATE('01/04/2026','DD/MM/YYYY') AND TO_DATE('30/04/2026','DD/MM/YYYY')
 -- AND ost2.org_structure_key IN (3761, 4241)
GROUP BY
  CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
  END,
  to_char(swl.performed_date,'YYYY'),
  to_char(swl.performed_date,'MM'),
  site_m_tipohorario(swl.performed_date),
  site_m_tipodia(swl.performed_date),
  pc.description,
  ordp.description,
  wlf.name,
  pkgworklist.ppsflagset(swl.pps_key);
  
  
