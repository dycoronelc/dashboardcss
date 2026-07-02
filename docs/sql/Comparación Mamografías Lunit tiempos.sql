SELECT
'2025' as año,
'Agenda' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(swl.scheduled_date - sps.scheduled_on_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join sps on sps.sps_id = swl.sps_id
where sps.scheduled_on_date  between to_date('23/03/2025','DD/MM/YYYY') and to_date('15/09/2025','DD/MM/YYYY')
and swl.scheduled_date >= sps.scheduled_on_date
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2025' as año,
'Informe' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(vrt.approved_date - swl.performed_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where vrt.approved_date between to_date('23/03/2025','DD/MM/YYYY') and to_date('15/09/2025','DD/MM/YYYY')
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2025' as año,
'Total' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(vrt.approved_date - sps.scheduled_on_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join sps on sps.sps_id = swl.sps_id
inner join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where vrt.approved_date between to_date('23/03/2025','DD/MM/YYYY') and to_date('15/09/2025','DD/MM/YYYY')
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2025' as año,
'Productividad' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
count(swl.pps_key) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
where swl.performed_date between to_date('23/03/2025','DD/MM/YYYY') and to_date('15/09/2025','DD/MM/YYYY')
and swl.status_key  >  90
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2025' as año,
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
where sps.scheduled_on_date  between to_date('23/03/2025','DD/MM/YYYY') and to_date('15/09/2025','DD/MM/YYYY')
and swl.scheduled_date >= sps.scheduled_on_date
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2025' as año,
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
where vrt.approved_date  between to_date('23/03/2025','DD/MM/YYYY') and to_date('15/09/2025','DD/MM/YYYY') 
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2025' as año,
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
where swl.performed_date  between to_date('23/03/2025','DD/MM/YYYY') and to_date('15/09/2025','DD/MM/YYYY')
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
and swl.status_key  >  90
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

UNION

SELECT
'2024' as año,
'Agenda' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(swl.scheduled_date - sps.scheduled_on_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join sps on sps.sps_id = swl.sps_id
where sps.scheduled_on_date  between to_date('23/03/2024','DD/MM/YYYY') and to_date('15/09/2024','DD/MM/YYYY')
and swl.scheduled_date >= sps.scheduled_on_date
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2024' as año,
'Informe' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(vrt.approved_date - swl.performed_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where vrt.approved_date between to_date('23/03/2024','DD/MM/YYYY') and to_date('15/09/2024','DD/MM/YYYY')
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2024' as año,
'Total' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
avg(vrt.approved_date - sps.scheduled_on_date) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join sps on sps.sps_id = swl.sps_id
inner join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where vrt.approved_date between to_date('23/03/2024','DD/MM/YYYY') and to_date('15/09/2024','DD/MM/YYYY')
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2024' as año,
'Productividad' as tipo,
'CSS' as u_ejecutora,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as Modalidad,
count(swl.pps_key) as Numero
FROM site_worklist swl
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
where swl.performed_date between to_date('23/03/2024','DD/MM/YYYY') and to_date('15/09/2024','DD/MM/YYYY')
and swl.status_key  >  90
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2024' as año,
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
where sps.scheduled_on_date  between to_date('23/03/2024','DD/MM/YYYY') and to_date('15/09/2024','DD/MM/YYYY')
and swl.scheduled_date >= sps.scheduled_on_date
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2024' as año,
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
where vrt.approved_date  between to_date('23/03/2024','DD/MM/YYYY') and to_date('15/09/2024','DD/MM/YYYY') 
and swl.status_key = 160
and vrt.approved_date - swl.performed_date <= 360
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))

union

SELECT
'2024' as año,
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
where swl.performed_date  between to_date('23/03/2024','DD/MM/YYYY') and to_date('15/09/2024','DD/MM/YYYY')
AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'
and swl.status_key  >  90
group by
ost2.org_structure_key, 
ost2.description,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description))



