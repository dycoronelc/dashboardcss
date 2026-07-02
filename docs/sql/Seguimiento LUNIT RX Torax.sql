SELECT
pkgworklist.primarypatientid(swl.patient_person_key) AS Cedula,
pkgworklist.fullname(swl.patient_person_key) AS Paciente,
per.mobile_phone_number as Telefono, 
swl.performed_date AS fecha,
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
	WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
	WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
	WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
	WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
	ELSE ost2.description 
END AS u_ejecutora,
ordp.description as Prioridad,
pkgworklist.proceduredescription(swl.sps_id, swl.pps_key),
spps.RESULTADO_IA AS ResultadoLunit,
spps.analisis_tb_ia as AnalisisTb,
swl.status as Estado
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join person per on per.person_key = swl.patient_person_key
INNER JOIN sps_code spsc ON swl.sps_code_key = spsc.sps_code_key
INNER JOIN site_pps spps ON spps.pps_key = swl.pps_key
INNER JOIN orders ord ON ord.order_key = swl.order_key
LEFT JOIN order_priority ordp ON ordp.priority_key = ord.priority_key
WHERE swl.status_key > 90
AND swl.performed_date between TO_DATE('20/07/2024','DD/MM/YYYY')  AND TO_DATE('18/12/2025','DD/MM/YYYY')  
AND spps.analisis_tb_ia IS NOT NULL
AND spps.analisis_tb_ia > 45
--AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(spsc.description)) = 'Radiologia Convencional'
AND pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) like 'Rx%'