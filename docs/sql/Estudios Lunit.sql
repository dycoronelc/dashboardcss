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
swl.performed_date AS fecha,
site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) AS Estudio,
pkgworklist.fullname(swl.patient_person_key) AS Paciente,
spps.RESULTADO_IA AS ResultadoLunit,
spps.densidad_mama_ia as DensidadMama,
spps.analisis_tb_ia as AnalisisTb,
spps.fibrosis_ia as Fibrosis,
spps.nodulos_ia as Nodulos
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN site_pps spps ON spps.pps_key = swl.pps_key
WHERE swl.status_key > 90
AND swl.performed_date between TO_DATE('23/03/2025','DD/MM/YYYY')  AND TO_DATE('18/12/2025','DD/MM/YYYY')  
and spps.RESULTADO_IA > 30
--AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Mamografía'