SELECT
to_char(swl.performed_date,'YYYY') as Año,
to_char(swl.performed_date,'MM') as Mes,
CASE 
    WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
END AS u_ejecutora,
site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(spsc.description)) as Modalidad,
b.code, 
b.description, 
count(swl.pps_key) as Estudios,
sum(case when swl.status_key = 160 then 1 else 0 end) as Informes
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN sps_code spsc ON swl.sps_code_key = spsc.sps_code_key
inner join pps on swl.pps_key = pps.pps_key
INNER JOIN birads b ON b.birads_key = pps.birads_key
where swl.status_key  > 90
and swl.performed_date between to_date('01/04/2025','DD/MM/YYYY') and to_date('31/03/2026','DD/MM/YYYY')
and site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(spsc.description)) = 'Mamografía'
and b.code in ('C4', 'C4A', 'C4B', 'C4C', 'C5')
group by
to_char(swl.performed_date,'YYYY'),
to_char(swl.performed_date,'MM'),
CASE 
    WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
END,
site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(spsc.description)),
b.code, 
b.description
