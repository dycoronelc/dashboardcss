-- Datos generales
SELECT
  TO_CHAR(swl.performed_date, 'YYYY') AS ano,
  TO_CHAR(swl.performed_date, 'MM') AS mes,
  CASE 
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 4740
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 4841
    WHEN ost2.org_structure_key =  4492 THEN 3751
    WHEN ost2.org_structure_key =  4560 THEN 3756
    ELSE ost2.org_structure_key 
  END AS codigo,
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
	ELSE ost2.description 
END AS u_ejecutora,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
  pc.description AS tipopaciente,
  COUNT(DISTINCT swl.patient_person_key || TO_CHAR(swl.performed_date, 'DD/MM/YYYY')) AS pacientes,
  COUNT(swl.pps_key) AS realizados,
  SUM(CASE WHEN swl.status_key = 160 THEN 1 ELSE 0 END) AS informados,
  ROUND(AVG(CASE 
    WHEN vrt.approved_date IS NOT NULL THEN vrt.approved_date - swl.performed_date
    ELSE 0
  END), 2) AS dias
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
LEFT JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
WHERE swl.status_key > 90
  AND swl.performed_date >= TO_DATE('01/01/2023','DD/MM/YYYY')
  AND pc.patient_class_key IN (1,2,3)
  AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX')
  AND ost2.org_structure_key <> 4492
GROUP BY
  TO_CHAR(swl.performed_date, 'YYYY'),
  TO_CHAR(swl.performed_date, 'MM'),
  ost2.org_structure_key,
  ost2.description,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)),
  pc.description;

-- Radiólogos
SELECT
  TO_CHAR(vrt.approved_date, 'YYYY') AS ano,
  TO_CHAR(vrt.approved_date, 'MM') AS mes,
  CASE 
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 4740
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 4841
	WHEN ost2.org_structure_key =  4492 THEN 3751
    WHEN ost2.org_structure_key =  4560 THEN 3756
    ELSE ost2.org_structure_key 
  END AS codigo,
  CASE 
    WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
  END AS unidad,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
  pc.description AS tipopaciente,
  SUBSTR(TO_CHAR(perd.person_key), LENGTH(TO_CHAR(perd.person_key)) - 5, 6) as codigonombre,
  perd.first_name || ' ' || perd.last_name as nombre,
  COUNT(swl.pps_key) AS realizados,
  ROUND(AVG(vrt.approved_date - swl.performed_date), 2) AS dias,
  sum(lev.value_number) as valor
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
INNER JOIN PAN_REPORT_MAX_VERSION repv on (swl.report_key = repv.report_key)
INNER JOIN report rep on (repv.report_key  = rep.report_key and repv.max_version = rep.version)
INNER JOIN resource_id rid on (rep.approved_by_resource_id_key = rid.resource_id_key)
INNER JOIN person perd on (rid.person_key = perd.person_key)
INNER JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
INNER JOIN pps on pps.pps_key = swl.pps_key
INNER JOIN lookup_extension_val lev on (lev.lookup_extension_def_key = 1901 and pps.pps_code_key = lev.reference_table_pk)
where swl.status_key = 160 
and vrt.approved_date  >= to_date('01/07/2025','DD/MM/YYYY')
AND pc.patient_class_key IN (1,2,3)
AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX')
AND ost2.org_structure_key <> 4492
AND perd.person_key NOT IN ('9271030206480', '9281032900796', '9271030267290', '9271032217686')
group by 
to_char(vrt.approved_date,'YYYY'),
to_char(vrt.approved_date,'MM'),
ost2.org_structure_key,
ost2.description,
site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)),
pc.description,
SUBSTR(TO_CHAR(perd.person_key), LENGTH(TO_CHAR(perd.person_key)) - 5, 6),
perd.first_name || ' ' || perd.last_name

-- Técnicos
SELECT
  TO_CHAR(swl.performed_date, 'YYYY') AS ano,
  TO_CHAR(swl.performed_date, 'MM') AS mes,
  CASE 
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 4740
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 4841
	WHEN ost2.org_structure_key =  4492 THEN 3751
    WHEN ost2.org_structure_key =  4560 THEN 3756
    ELSE ost2.org_structure_key 
  END AS codigo,
  CASE 
    WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
  END AS unidad,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
  pc.description AS tipopaciente,
  SUBSTR(TO_CHAR(perd.person_key), LENGTH(TO_CHAR(perd.person_key)) - 5, 6) as codigonombre,
  perd.first_name || ' ' || perd.last_name as nombre,
  COUNT(swl.pps_key) AS realizados,
  sum(lev.value_number) as valor
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
INNER JOIN pps_person_reference ppsp on (swl.pps_key = ppsp.pps_key and ppsp.person_reference_type_key = 8)
INNER JOIN resource_id rid on (rid.resource_id_key = ppsp.resource_id_key)
INNER JOIN person perd on (rid.person_key = perd.person_key)
INNER JOIN pps on pps.pps_key = swl.pps_key
INNER JOIN lookup_extension_val lev on (lev.lookup_extension_def_key = 1901 and pps.pps_code_key = lev.reference_table_pk)
where swl.status_key > 90 
and swl.performed_date  >= to_date('01/07/2025','DD/MM/YYYY')
AND pc.patient_class_key IN (1,2,3)
AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX')
AND ost2.org_structure_key <> 4492
AND perd.person_key NOT IN (
'9271032671259','9271030207739','9271030206396','9271030355281',
'9271030745318','9271031313779','9271031313788','9271032217686',
'9271030206676','9271032186046','9271030206480','9271032736389',
'9271030207003','9281032865142'
)
group by 
to_char(swl.performed_date,'YYYY'),
to_char(swl.performed_date,'MM'),
ost2.org_structure_key,
ost2.description,
site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)),
pc.description,
SUBSTR(TO_CHAR(perd.person_key), LENGTH(TO_CHAR(perd.person_key)) - 5, 6),
perd.first_name || ' ' || perd.last_name

-- Equipos

SELECT
  TO_CHAR(swl.performed_date, 'YYYY') AS ano,
  TO_CHAR(swl.performed_date, 'MM') AS mes,
  CASE 
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 4740
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 4841
	WHEN ost2.org_structure_key =  4492 THEN 3751
    WHEN ost2.org_structure_key =  4560 THEN 3756
    ELSE ost2.org_structure_key 
  END AS codigo,
  CASE 
    WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
  END AS unidad,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
  pc.description AS tipopaciente,
  mod.code as codigoequipo,
  mod.description as equipo,
  COUNT(swl.pps_key) AS realizados
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
INNER JOIN pps pps on pps.pps_key = swl.pps_key
INNER JOIN modality mod on mod.modality_key = pps.modality_key 
where swl.status_key > 90 
and swl.performed_date  >= to_date('01/07/2025','DD/MM/YYYY')
AND pc.patient_class_key IN (1,2,3)
AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX')
AND ost2.org_structure_key <> 4492
group by 
to_char(swl.performed_date,'YYYY'),
to_char(swl.performed_date,'MM'),
ost2.org_structure_key,
ost2.description,
site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)),
pc.description,
mod.code,
mod.description

-- Productividad y tiempos 

SELECT
'Agenda' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(swl.scheduled_date - sps.scheduled_on_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join sps on sps.sps_id = swl.sps_id
where sps.scheduled_on_date  between to_date('01/01/2025','DD/MM/YYYY') and to_date('30/06/2025','DD/MM/YYYY')
and swl.scheduled_date >= sps.scheduled_on_date
AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX','OT','RT','PT')
AND ost2.org_structure_key <> 4492
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'Informe' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(vrt.approved_date - swl.performed_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where vrt.approved_date between to_date('01/01/2025','DD/MM/YYYY') and to_date('30/06/2025','DD/MM/YYYY')
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX','OT','RT','PT')
AND ost2.org_structure_key <> 4492
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'Productividad' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
count(swl.pps_key) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
where swl.performed_date between to_date('01/01/2025','DD/MM/YYYY') and to_date('30/06/2025','DD/MM/YYYY')
and swl.status_key  >  90
AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX','OT','RT','PT')
AND ost2.org_structure_key <> 4492
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'Agenda' as tipo,
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	ELSE ost2.description 
END AS u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(swl.scheduled_date - sps.scheduled_on_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps on sps.sps_id = swl.sps_id
where sps.scheduled_on_date  between to_date('01/01/2024','DD/MM/YYYY') and to_date('30/06/2024','DD/MM/YYYY')
and swl.scheduled_date >= sps.scheduled_on_date
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'Informe' as tipo,
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	ELSE ost2.description 
END AS u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(vrt.approved_date - swl.performed_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where vrt.approved_date  between to_date('01/01/2024','DD/MM/YYYY') and to_date('30/06/2024','DD/MM/YYYY') 
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'Productividad' as tipo,
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	ELSE ost2.description 
END AS u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
count(swl.pps_key) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
where swl.performed_date  between to_date('01/01/2024','DD/MM/YYYY') and to_date('30/06/2024','DD/MM/YYYY')
and swl.status_key  >  90
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

