SELECT
to_char(swl.approved_date,'YYYY') as Agno,
to_char(swl.approved_date,'MM') as Mes,
ost2.province as Provincia,
ost2.city as Distrito,
ost2.code as Codigo,
ost2.description as Unidad,
tipomodalidad(substr(swl.modality_type,1,2),rpc.description) as Modalidad,
tipodia(swl.approved_date) as TipoDia,
tipohorario(vrt.approved_date) as TipoHora,
perd.first_name || ' ' || perd.last_name as Nombre,
rpc.description as Procedimiento,
pac.description as Tipo,
count(swl.pps_key) as Estudios,
avg(diashabiles(swl.scheduled_date,swl.approved_date)) as Dias,
sum(lev.value_number) as valor
FROM site_worklist swl
inner join org_structure ost on ost.org_structure_key = swl.org_structure_key
inner join org_structure ost2 on ost2.org_structure_key = ost.parent_org_structure_key
inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
inner join PAN_REPORT_MAX_VERSION repv on (swl.report_key = repv.report_key)
inner join report rep on (repv.report_key  = rep.report_key and repv.max_version = rep.version)
inner join resource_id rid on (rep.approved_by_resource_id_key = rid.resource_id_key)
inner join person perd on (rid.person_key = perd.person_key)
inner join vwreportingtime2 vrt on vrt.sps_id = swl.sps_id
inner join pps on pps.pps_key = swl.pps_key
inner join lookup_extension_val lev on (lev.lookup_extension_def_key = 1901 and pps.pps_code_key = lev.reference_table_pk)
inner join visit vis ON vis.visit_key = swl.visit_key 
inner join patient_class pac ON pac.patient_class_key = vis.patient_class_key
where swl.status_key = 160 and swl.scheduled_date  >= to_date('$mesagno','DD/MM/YYYY')
group by 
to_char(swl.approved_date,'YYYY'),
to_char(swl.approved_date,'MM'),
ost2.province,
ost2.city,
ost2.code,
ost2.description,
tipomodalidad(substr(swl.modality_type,1,2), rpc.description),
tipodia(swl.approved_date),
tipohorario(vrt.approved_date),
perd.first_name || ' ' || perd.last_name,
rpc.description,
pac.description
";