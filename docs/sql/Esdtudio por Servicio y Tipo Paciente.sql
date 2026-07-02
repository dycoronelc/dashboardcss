SELECT
to_char(swl.performed_date,'YYYY') as Año,
to_char(swl.performed_date,'MM') as Mes,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
og.name as Servicio,
pc.description AS tipopaciente,
count(swl.pps_key) as Estudios,
sum(case when swl.status_key = 160 then 1 else 0 end) as Informados
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on swl.sps_code_key = spsc.sps_code_key
INNER JOIN visit vis ON swl.visit_key = vis.visit_key
INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
inner join ordering_organization og on (swl.ordering_organization_key = og.ordering_organization_key)
where swl.status_key >= 100
and swl.performed_date between to_date('01/01/2025','DD/MM/YYYY') and to_date('31/12/2025','DD/MM/YYYY')
and og.name = 'Infectología'
and ost2.org_structure_key IN (4841, 4842, 4860)
group by
to_char(swl.performed_date,'YYYY'),
to_char(swl.performed_date,'MM'),
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)),
og.name,
pc.description