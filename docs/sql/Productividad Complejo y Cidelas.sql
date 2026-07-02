select 
CASE 
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    ELSE ost2.description 
END AS unidad,
to_char(swl.performed_date,'MM') as Mes,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
count(swl.pps_key) as Estudios,
sum(case when swl.status_key = 160 then 1 else 0 end) as Informes
from site_worklist swl
inner join org_structure ost on  ost.org_structure_key = swl.org_structure_key
inner join org_structure ost2 on  ost2.org_structure_key = ost.parent_org_structure_key
inner join sps_code spsc on spsc.sps_code_key = swl.sps_code_key
where swl.status_key > 90
and ost2.org_structure_key in (3747, 4220, 4740, 4840, 4841, 4842, 4860, 5060, 5160)
and swl.performed_date between to_date('01/01/2026','DD/MM/YYYY') and to_date('28/04/2026','DD/MM/YYYY')
group by
CASE 
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    ELSE ost2.description 
END,
to_char(swl.performed_date,'MM'),
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description))
