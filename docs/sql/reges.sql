SELECT
to_char(swl.scheduled_date,'YYYY') as AGNO,
to_char(swl.scheduled_date,'MM') as MES,
ost2.code as CODIGO,
ost2.description as UNIDAD,
tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)) as MODALIDAD,
pc.description as TIPO,
gen.description as SEXO,
tipoAsegurado(pct.patient_class_key,pcb.patient_class_key) as TIPOASEGURADO,
tipohetario(per.birth_date,swl.scheduled_date) as GRUPOHETARIO,
case
when pco.description is Null then 'Local' else pco.description
end as TIPOORIGEN,
count(swl.pps_key) as ESTUDIOS,
count(distinct to_char(swl.scheduled_date,'YYYYMMDD') || swl.patient_person_key) as PACIENTES
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join rp_code rpc on swl.rp_code_key = rpc.rp_code_key
inner join visit vis on swl.visit_key = vis.visit_key
inner join site_visit svis on swl.visit_key = svis.visit_key
inner join person per on swl.patient_person_key = per.person_key
inner join gender gen ON gen.gender_key = per.gender_key
inner join patient_class pc on vis.patient_class_key = pc.patient_class_key
left join patient_class pct on svis.patient_insured_key = pct.patient_class_key
left join patient_class pcb on svis.patient_beneficiary_key = pcb.patient_class_key
left join patient_class pco on svis.patient_origin_key = pco.patient_class_key
where swl.status_key > 90 and swl.modality_type <> 'IO' 
and swl.scheduled_date >= to_date('$mesagno','DD/MM/YYYY')
GROUP BY
to_char(swl.scheduled_date,'YYYY'),
to_char(swl.scheduled_date,'MM'),
ost2.code,
ost2.description,
tipoModalidad(substr(swl.modality_type,1,2),upper(rpc.description)),
pc.description,
gen.description,
tipoAsegurado(pct.patient_class_key,pcb.patient_class_key),
case
when pco.description is Null then 'Local' else pco.description
end,
tipohetario(per.birth_date,swl.scheduled_date)