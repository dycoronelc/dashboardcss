SELECT
to_char(swl.performed_date,'MM') as Mes,
site_m_tipomodalidad(substr(swl.modality_type,1,2), upper(spsc.description)) as Modalidad,
pc.description as TipoPaciente,
case
when nvl(pct.patient_class_key,1822) in (1822, 1880, 0) then 'Aseg. Activo'
when pct.patient_class_key = 1824 then 'No Asegurado'
when pct.patient_class_key = 1900 then 'Aseg. Pensionado / Jubilado'
when pct.patient_class_key = 1823 then
     case
     when nvl(pcb.patient_class_key,1840) in (1840, 1845, 1846, 1848, 0) then 'Aseg. Pensionado / Jubilado'
     when pcb.patient_class_key in (1841, 1847) then 'Benef. Esposa / Esposo'
     when pcb.patient_class_key = 1842 then 'Benef. Hijo'
     when pcb.patient_class_key = 1843 then 'Benef. Padres'
     when pcb.patient_class_key = 1844 then 'Benef. Esposo Inválido'
     end
end as TipoAsegurado,
spsc.description as GrupoEstudio,
case
when pco.description is Null then 'Local' else pco.description
end as TipoOrigen,
case when per.birth_date is null then 'NO ESPECIFICADO'
else
  case
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 5  then '00-04'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 10 then '05-09'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 15 then '10-14'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 20 then '15-19'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 25 then '20-24'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 30 then '25-29'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 35 then '30-34'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 40 then '35-39'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 45 then '40-44'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 50 then '45-49'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 55 then '50-54'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 60 then '55-59'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 65 then '60-64'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 70 then '65-69'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 75 then '70-74'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 80 then '75-79'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 85 then '80-84'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 90 then '85-89'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 95 then '90-94'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) >= 95 then '95- '
  else 'NO ESPECIFICADO' end
end as GrupoHetario,
count(swl.PPS_KEY) as Estudios,
count(distinct swl.patient_person_key || to_char(swl.performed_date,'DD/MM/YYYY')) as Pacientes,
count(distinct swl.patient_person_key) as Cedulas,
to_char(avg(site_m_diashabiles(trunc(vis.created_on_date),trunc(swl.performed_date))),'99.99') as DiasEsperaRe,
to_char(avg(case when swl.status_key = 160 then site_m_diashabiles(trunc(swl.performed_date),trunc(vrt.approved_date)) else null end),'99.99') as DiasEsperaIn
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on swl.sps_code_key = spsc.sps_code_key
inner join person per on swl.patient_person_key = per.person_key
inner join sps sps on sps.sps_id = swl.sps_id
inner join visit vis on swl.visit_key = vis.visit_key
inner join site_visit svis on swl.visit_key = svis.visit_key
inner join patient_class pc on vis.patient_class_key = pc.patient_class_key
left join patient_class pct on svis.patient_insured_key = pct.patient_class_key
left join patient_class pcb on svis.patient_beneficiary_key = pcb.patient_class_key
left join patient_class pco on svis.patient_origin_key = pco.patient_class_key
left join vwreportingtime160 vrt on vrt.site_worklist_key = swl.site_worklist_key
where 
swl.status_key > 90 
and ost2.org_structure_key IN (5480, 5520) 
and swl.performed_date >= to_date('01/01/2026','DD/MM/YYYY')
group by
to_char(swl.performed_date,'MM'),
site_m_tipomodalidad(substr(swl.modality_type,1,2), upper(spsc.description)),
pc.description,
case
when nvl(pct.patient_class_key,1822) in (1822, 1880, 0) then 'Aseg. Activo'
when pct.patient_class_key = 1824 then 'No Asegurado'
when pct.patient_class_key = 1900 then 'Aseg. Pensionado / Jubilado'
when pct.patient_class_key = 1823 then
     case
     when nvl(pcb.patient_class_key,1840) in (1840, 1845, 1846, 1848, 0) then 'Aseg. Pensionado / Jubilado'
     when pcb.patient_class_key in (1841, 1847) then 'Benef. Esposa / Esposo'
     when pcb.patient_class_key = 1842 then 'Benef. Hijo'
     when pcb.patient_class_key = 1843 then 'Benef. Padres'
     when pcb.patient_class_key = 1844 then 'Benef. Esposo Inválido'
     end
end,
spsc.description,
case
when pco.description is Null then 'Local' else pco.description
end,
case when per.birth_date is null then 'NO ESPECIFICADO'
else
  case
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 5  then '00-04'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 10 then '05-09'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 15 then '10-14'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 20 then '15-19'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 25 then '20-24'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 30 then '25-29'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 35 then '30-34'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 40 then '35-39'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 45 then '40-44'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 50 then '45-49'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 55 then '50-54'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 60 then '55-59'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 65 then '60-64'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 70 then '65-69'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 75 then '70-74'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 80 then '75-79'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 85 then '80-84'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 90 then '85-89'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) < 95 then '90-94'
  when trunc((trunc(sysdate)-trunc(per.birth_date))/365) >= 95 then '95- '
  else 'NO ESPECIFICADO' end
end




