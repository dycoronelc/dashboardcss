SELECT
to_char(swl.performed_date,'MM') as "SCH_MONTH",
site_m_tipomodalidad(substr(swl.modality_type,1,2), upper(spsc.description)) as TIPO_MODALIDAD,
pkgworklist.ProcedureDescription(swl.sps_id, swl.pps_key) as "ESTUDIO",
OG.NAME as "SERV_CLINICO",
case
when SORD.CSS_ORIGIN_CODES = 001 then 'MINSA'
when SORD.CSS_ORIGIN_CODES = 002 then 'Clinica Privada'
when SORD.CSS_ORIGIN_CODES = 003 then 'Inst. Oncológico'
when SORD.CSS_ORIGIN_CODES = 004 then 'Inst. de Rehabilitación'
when SORD.CSS_ORIGIN_CODES = 005 then 'Hosp. Santo Tomas'
when SORD.CSS_ORIGIN_CODES = 006 then 'Hosp. del Niño'
when SORD.CSS_ORIGIN_CODES = 007 then 'Policlínica - CSS'
when SORD.CSS_ORIGIN_CODES = 008 then 'Hospital - CSS'
else 'NO ESPECIFICADO' END as "PROCEDENCIA",
pc.description as "TIPO_PACIENTE",
gen.description as Sexo,
case when per.birth_date is null then 'NO ESPECIFICADO' else
case when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 11 then '0-10'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 10 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 21 then '11-20'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 20 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 31 then '21-30'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 30 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 41 then '31-40'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 40 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 51 then '41-50'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 50 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 61 then '51-60'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 60 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 71 then '61-70'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 70 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 81 then '71-80'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 80 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 91 then '81-90'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 90 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 101 then '91-100'
else 'NO ESPECIFICADO' end end as "GRUPO_EDAD",
bpa.description as PartedelCuerpo,
count(swl.pps_key) as EstudiosRealizados,
count(distinct swl.patient_person_key || to_char(swl.performed_date,'DD/MM/YYYY')) as Pacientes
FROM site_worklist swl
inner join org_structure ost on (swl.org_structure_key = ost.org_structure_key)
inner join org_structure ost2 on (ost2.org_structure_key = ost.parent_org_structure_key)
inner join sps_code spsc on (swl.sps_code_key = spsc.sps_code_key)
inner join person per on (swl.patient_person_key = per.person_key)
inner join ordering_organization og on (swl.ordering_organization_key = og.ordering_organization_key)
inner join site_orders sord on (swl.order_key = sord.order_key)
inner join visit vis on (swl.visit_key = vis.visit_key)
inner join patient_class pc on (pc.patient_class_key = vis.patient_class_key)
inner join gender gen on gen.gender_key = per.gender_key
inner join body_part bpa on bpa.body_part_key = spsc.body_part_key
where swl.status_key > 90
and ost2.org_structure_key IN (5480, 5520)
group by
to_char(swl.performed_date,'MM'),
site_m_tipomodalidad(substr(swl.modality_type,1,2), upper(spsc.description)),
pkgworklist.ProcedureDescription(swl.sps_id, swl.pps_key),
OG.NAME,
case
when SORD.CSS_ORIGIN_CODES = 001 then 'MINSA'
when SORD.CSS_ORIGIN_CODES = 002 then 'Clinica Privada'
when SORD.CSS_ORIGIN_CODES = 003 then 'Inst. Oncológico'
when SORD.CSS_ORIGIN_CODES = 004 then 'Inst. de Rehabilitación'
when SORD.CSS_ORIGIN_CODES = 005 then 'Hosp. Santo Tomas'
when SORD.CSS_ORIGIN_CODES = 006 then 'Hosp. del Niño'
when SORD.CSS_ORIGIN_CODES = 007 then 'Policlínica - CSS'
when SORD.CSS_ORIGIN_CODES = 008 then 'Hospital - CSS'
else 'NO ESPECIFICADO' END,
pc.description,
gen.description,
case when per.birth_date is null then 'NO ESPECIFICADO' else
case when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 11 then '0-10'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 10 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 21 then '11-20'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 20 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 31 then '21-30'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 30 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 41 then '31-40'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 40 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 51 then '41-50'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 50 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 61 then '51-60'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 60 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 71 then '61-70'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 70 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 81 then '71-80'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 80 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 91 then '81-90'
when trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) > 90 and trunc((to_date((to_char(swl.performed_date,'yyyy')||'-'||to_char(swl.performed_date,'mm')||'-'||to_char(swl.performed_date,'dd')),'yyyy-mm-dd')-per.birth_date)/365) < 101 then '91-100'
else 'NO ESPECIFICADO' end end,
bpa.description