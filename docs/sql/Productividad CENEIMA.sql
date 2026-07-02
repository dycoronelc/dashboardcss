WITH recurso_unico AS (
  SELECT rid.person_key
  FROM resource_id rid
  WHERE rid.resource_role_key = 8 AND rid.resource_id NOT LIKE '%CSS'
  GROUP BY rid.person_key
)
SELECT
to_char(swl.performed_date,'YYYY') as Año,
to_char(swl.performed_date,'MM') as Mes, 
perd.first_name || ' ' || perd.last_name as Radiologo,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
count(swl.pps_key) as Estudios,
sum(case when swl.status_key = 100 then 1 else 0 end) as ExamenHecho,
sum(case when swl.status_key = 130 then 1 else 0 end) as Firma1,
sum(case when swl.status_key = 140 then 1 else 0 end) as Firma2,
sum(case when swl.status_key = 160 then 1 else 0 end) as Aprobado
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on spsc.sps_code_key = swl.sps_code_key
inner join site_orders sord on swl.order_key = sord.order_key
inner JOIN recurso_unico ru ON ru.person_key = sord.reading_physician
inner join person perd on ru.person_key = perd.person_key
where swl.status_key between 100 and 160
and swl.performed_date between to_date('01/01/2025','DD/MM/YYYY') and to_date('26/03/2026','DD/MM/YYYY')
and ost2.org_structure_key IN (4841, 4842, 4860)
group by
to_char(swl.performed_date,'YYYY'),
to_char(swl.performed_date,'MM'),
perd.first_name || ' ' || perd.last_name,
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description))


