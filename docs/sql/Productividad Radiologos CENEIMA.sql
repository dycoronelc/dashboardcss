SELECT
to_char(vr2.approved_date,'YYYY') as Año,
to_char(vr2.approved_date,'MM') as Mes,
perd.person_key,
perd.first_name || ' ' || perd.last_name as Radiologo,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
count(swl.pps_key) as Estudios
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on swl.sps_code_key = spsc.sps_code_key
inner join vwreportingtime160 vr2 on swl.site_worklist_key = vr2.site_worklist_key
inner join PAN_REPORT_MAX_VERSION repv on (swl.report_key = repv.report_key)
inner join report rep on (repv.report_key  = rep.report_key and repv.max_version = rep.version)
inner join resource_id rid on (rep.approved_by_resource_id_key = rid.resource_id_key)
inner join person perd on (rid.person_key = perd.person_key)
where swl.status_key = 160
and vr2.approved_date BETWEEN TO_DATE('01/01/2025','DD/MM/YYYY') AND TO_DATE('26/03/2026','DD/MM/YYYY')
and ost2.org_structure_key IN (4841, 4842, 4860)
group by
to_char(vr2.approved_date,'YYYY'),
to_char(vr2.approved_date,'MM'),
perd.person_key,
perd.first_name || ' ' || perd.last_name,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description))








