WITH recurso_unico AS (
  SELECT rid.person_key
  FROM resource_id rid
  WHERE rid.resource_role_key = 8 AND rid.resource_id NOT LIKE '%CSS'
  GROUP BY rid.person_key
)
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
  to_char(swl.performed_date,'DD/MM/YYYY') as Fecha,
  pkgworklist.primarypatientid(swl.patient_person_key) as Cedula,
  pkgworklist.fullname(swl.patient_person_key) AS Nombre,
  pc.description AS tipopaciente,
  swl.modality_type AS Modalidad,
  pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) AS Estudio,
  perd.first_name || ' ' || perd.last_name as "MEDICO_ASIGNADO"
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
inner join site_orders sord on swl.order_key = sord.order_key
inner JOIN recurso_unico ru ON ru.person_key = sord.reading_physician
inner join person perd on ru.person_key = perd.person_key
WHERE swl.status_key between 100 and 150
  AND swl.performed_date < SYSDATE - 90
  AND (upper(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) like '%CORON%' OR swl.modality_type in ('US', 'MG', 'CT'))
  
  
  
  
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
  to_char(swl.scheduled_date,'DD/MM/YYYY') as Fecha,
  pkgworklist.primarypatientid(swl.patient_person_key) as Cedula,
  pkgworklist.fullname(swl.patient_person_key) AS Nombre,
  pc.description AS tipopaciente,
  swl.modality_type AS Modalidad,
  pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) AS Estudio
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
WHERE swl.status_key = 40
  AND swl.scheduled_date >= to_date('01/08/2026', 'DD/MM/YYYY')
  AND (upper(pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)) like '%CORON%' OR swl.modality_type in ('US', 'MG', 'CT'))
  
  
  SELECT
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
	ELSE ost2.description 
END AS u_ejecutora,
to_char(swl.scheduled_date,'YYYY') as Año,
to_char(swl.scheduled_date,'MM') as Mes,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
pc.description AS tipopaciente,
--pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) as Estudio,
count(swl.sps_id) as Estudios
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on swl.sps_code_key = spsc.sps_code_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
where swl.status_key = 40
and swl.scheduled_date > to_date('12/11/2025','DD/MM/YYYY')
AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX','OT')
group by
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
	ELSE ost2.description 
END,
to_char(swl.scheduled_date,'YYYY'),
to_char(swl.scheduled_date,'MM'),
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)),
pc.description
--pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)








SELECT 
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
	ELSE ost2.description 
END AS u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
spsc.description,
count(swl.sps_id) as Estudios
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on swl.sps_code_key = spsc.sps_code_key
where swl.status_key = 40
and swl.scheduled_date >= to_date('25/11/2025','DD/MM/YYYY')
group by
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
	ELSE ost2.description 
END,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)),
spsc.description


