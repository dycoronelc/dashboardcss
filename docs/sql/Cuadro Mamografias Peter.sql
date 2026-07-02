SELECT
ost2.province,
CASE 
            WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
            WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
            WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
            WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
            WHEN ost2.org_structure_key = 4492 THEN 'Policlínica Manuel Maria Valdes'
            WHEN ost2.org_structure_key = 4560 THEN 'ULAPS Portobelo'
            ELSE ost2.description
        END as Unidad,
count(swl.pps_key) as Estudios,
count(distinct swl.patient_person_key || to_char(swl.performed_date,'DD/MM/YYYY')) as Pacientes
FROM site_worklist swl
inner join org_structure ost on swl.org_structure_key = ost.org_structure_key
inner join org_structure ost2 on ost.parent_org_structure_key = ost2.org_structure_key
INNER JOIN sps_code spsc ON swl.sps_code_key = spsc.sps_code_key
inner join person per ON per.person_key = swl.patient_person_key
where swl.status_key  > 90
and swl.performed_date between to_date('01/01/2025','DD/MM/YYYY') and to_date('31/12/2025','DD/MM/YYYY')
and site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(spsc.description)) like 'Mamo%'
and per.birth_date IS NOT NULL
and swl.performed_date > per.birth_date
and TRUNC(MONTHS_BETWEEN(swl.performed_date, per.birth_date) / 12) between 40 and 74 
group by
ost2.province,
CASE 
            WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
            WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
            WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
            WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
            WHEN ost2.org_structure_key = 4492 THEN 'Policlínica Manuel Maria Valdes'
            WHEN ost2.org_structure_key = 4560 THEN 'ULAPS Portobelo'
            ELSE ost2.description
        END
order by 1
