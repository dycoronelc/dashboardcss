SELECT
to_char(swl.scheduled_date,'YYYY') as Agno,
to_char(swl.scheduled_date,'MM') as Mes,
ost2.province as Provincia,
ost2.city as Distrito,
ost2.code as Codigo,
ost2.description as Unidad,
tipomodalidad(substr(swl.modality_type,1,2),rpc.description) as Modalidad,
tipodia(swl.scheduled_date) as TipoDia,
tipohorario(swl.scheduled_date) as TipoHora,
mod.code as CodigoEquipo,
mod.description as Equipo,
rpc.description as Procedimiento,
pc.description as Tipo,
gen.description as Sexo,
tipoasegurado(pct.patient_class_key,pcb.patient_class_key) as TipoAsegurado,
count(DISTINCT swl.patient_person_key) as Personas,
count(DISTINCT swl.patient_person_key || to_char(swl.scheduled_date,'YYYYMMDD')) as Pacientes,
sum(case when swl.status_key = 40 then 1 else 0 end) as Agendados,
sum(case when swl.status_key = 50 then 1 else 0 end) as Cancelados,
sum(case when swl.status_key > 90 then 1 else 0 end) as Realizados,
sum(case when swl.status_key = 160 then 1 else 0 end) as Informados,
sum(case when swl.status_key = 160 and informeRemoto(ost2.org_structure_key, swl.report_key) = 1 then 1 else 0 end) as InformadosR,
sum(case when swl.status_key = 160 and informeRemoto(ost2.org_structure_key, swl.report_key) = 0 then 1 else 0 end) as InformadosL,
avg(case when swl.status_key = 160 then diashabiles(vrt.exam_done_date,vrt.approved_date) else 1 end) as Dias,
avg(vrt.exam_done_date - sps.scheduled_on_date) as Espera,
avg(swl.scheduled_date - sps.scheduled_on_date) as Esperaagenda
FROM site_worklist swl
inner join org_structure ost on ost.org_structure_key = swl.org_structure_key
inner join org_structure ost2 on ost2.org_structure_key = ost.parent_org_structure_key
inner join vwreportingtime2 vrt on vrt.sps_id = swl.sps_id
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join pps pps on pps.pps_key = swl.pps_key
inner join modality mod on mod.modality_key = pps.modality_key 
inner join sps sps ON sps.sps_id = swl.sps_id
inner join person per ON per.person_key = swl.patient_person_key
inner join gender gen ON gen.gender_key = per.gender_key
inner join site_visit svis ON swl.visit_key = svis.visit_key
inner join visit vis ON vis.visit_key = swl.visit_key
inner join patient_class pc ON vis.patient_class_key = pc.patient_class_key
left join patient_class pct ON svis.patient_insured_key = pct.patient_class_key
left join patient_class pcb ON svis.patient_beneficiary_key = pcb.patient_class_key
where swl.scheduled_date >= to_date('$mesagno','DD/MM/YYYY')
group by 
to_char(swl.scheduled_date,'YYYY'),
to_char(swl.scheduled_date,'MM'),
ost2.province,
ost2.city,
ost2.code,
ost2.description,
tipomodalidad(substr(swl.modality_type,1,2), rpc.description),
tipodia(swl.scheduled_date),
tipohorario(swl.scheduled_date),
mod.code,
mod.description,
rpc.description,
pc.description,
gen.description,
tipoasegurado(pct.patient_class_key,pcb.patient_class_key)