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
perd.first_name || ' ' || perd.last_name as Nombre,
rpc.description as Procedimiento,
pac.description as Tipo,
count(swl.pps_key) as Estudios,
sum(lev.value_number) as valor
FROM site_worklist swl
inner join org_structure ost on ost.org_structure_key = swl.org_structure_key
inner join org_structure ost2 on ost2.org_structure_key = ost.parent_org_structure_key
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join pps_person_reference ppsp on (swl.pps_key = ppsp.pps_key and ppsp.person_reference_type_key = 8)
inner join resource_id rid on (rid.resource_id_key = ppsp.resource_id_key)
inner join person perd on (rid.person_key = perd.person_key)
inner join pps on pps.pps_key = swl.pps_key
inner join lookup_extension_val lev on (lev.lookup_extension_def_key = 1901 and pps.pps_code_key = lev.reference_table_pk)
inner join visit vis ON vis.visit_key = swl.visit_key 
inner join patient_class pac ON pac.patient_class_key = vis.patient_class_key
where swl.status_key > 90 and swl.scheduled_date >= to_date('$mesagno','DD/MM/YYYY')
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
perd.first_name || ' ' || perd.last_name,
rpc.description,
pac.description