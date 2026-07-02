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
to_char(vr2.approved_date,'WW') as Semana,
perd.person_key,
perd.first_name || ' ' || perd.last_name as Radiologo,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
site_m_tipohorario(vr2.approved_date) as Horario,
count(swl.pps_key) as Estudios,
ROUND(AVG(CASE 
    WHEN vr2.approved_date IS NOT NULL THEN vr2.approved_date - swl.performed_date
    ELSE 0
  END), 2) AS dias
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
and vr2.approved_date >= to_date('01/01/2025','DD/MM/YYYY')
and perd.person_key in (9271030206516, 
9271030207462, 9271030498630, 9271030206572,
9271030207374, 9271030573145, 9271030206974, 9271030207469, 
9271031079857, 9271031748549, 9271030206645, 9271030207464, 
9271031788406, 9271030206473, 9271030206975, 9271030496565, 
9271030503426 
)
group by
CASE 
	WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
END,
to_char(vr2.approved_date,'WW'),
perd.person_key,
perd.first_name || ' ' || perd.last_name,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)),
site_m_tipohorario(vr2.approved_date)




SELECT
to_char(vr2.approved_date,'MM') as Mes,
site_m_tipohorario(vr2.approved_date) as Horario,
perd.person_key,
perd.first_name || ' ' || perd.last_name as Radiologo,
count(swl.pps_key) as Estudios,
SUM(lev.value_number) AS Puntos
FROM site_worklist swl
inner join vwreportingtime160 vr2 on swl.site_worklist_key = vr2.site_worklist_key
inner join PAN_REPORT_MAX_VERSION repv on (swl.report_key = repv.report_key)
inner join report rep on (repv.report_key  = rep.report_key and repv.max_version = rep.version)
inner join resource_id rid on (rep.approved_by_resource_id_key = rid.resource_id_key)
inner join person perd on (rid.person_key = perd.person_key)
INNER JOIN pps pps ON pps.pps_key = swl.pps_key
INNER JOIN lookup_extension_val lev ON (
  lev.lookup_extension_def_key = 1901 
  AND pps.pps_code_key = lev.reference_table_pk
)
where swl.status_key = 160
and vr2.approved_date BETWEEN TO_DATE('01/01/2025','DD/MM/YYYY') AND TO_DATE('31/12/2025','DD/MM/YYYY')
and perd.person_key in (9271030206516, 
9271030207462, 9271030498630, 9271030206572,
9271030207374, 9271030573145, 9271030206974, 9271030207469, 
9271031079857, 9271031748549, 9271030206645, 9271030207464, 
9271031788406, 9271030206473, 9271030206975, 9271030496565, 
9271030503426 
)
group by
to_char(vr2.approved_date,'MM'),
site_m_tipohorario(vr2.approved_date),
perd.person_key,
perd.first_name || ' ' || perd.last_name