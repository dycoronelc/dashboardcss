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
rpc.description as Procedimiento,
pac.description as Tipo,
count(swl.sps_id) as Agendados, 
avg(swl.scheduled_date - sps.scheduled_on_date) as Espera
FROM site_worklist swl
inner join org_structure ost on ost.org_structure_key = swl.org_structure_key
inner join org_structure ost2 on ost2.org_structure_key = ost.parent_org_structure_key
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join sps sps on sps.sps_id = swl.sps_id
inner join visit vis ON vis.visit_key = swl.visit_key 
inner join patient_class pac ON pac.patient_class_key = vis.patient_class_key
where swl.status_key=40 and swl.scheduled_date >= CURRENT_DATE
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
rpc.description,
pac.description