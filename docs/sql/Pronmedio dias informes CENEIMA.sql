SELECT
to_char(vrt.approved_date,'YYYY') as Año,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
count(swl.pps_key) as Estudios,
TO_CHAR(avg(vrt.approved_date - swl.performed_date), 'FM9990.00', 'NLS_NUMERIC_CHARACTERS=''.,''') as Dias
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on spsc.sps_code_key = swl.sps_code_key
inner join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where swl.status_key = 160
and vrt.approved_date between to_date('01/01/2023','DD/MM/YYYY') and to_date('26/06/2026','DD/MM/YYYY')
and ost2.org_structure_key IN (4841, 4842, 4860)
group by
to_char(vrt.approved_date,'YYYY'),
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description))


