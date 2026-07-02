SELECT
  TO_CHAR(swl.performed_date, 'MM') AS mes,
  TO_CHAR(swl.performed_date, 'WW') AS semana,
  CASE 
    WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
  END AS unidad,
  site_m_tipohorario(swl.performed_date) as Turno,
  site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)) as Modalidad,
  mod.code as codigoequipo,
  mod.description as equipo,
  mod.ae_title,
  COUNT(distinct swl.pps_key) AS estudios,
  count(distinct swl.patient_person_key || to_char(swl.performed_date,'DD/MM/YYYY')) as Pacientes
FROM site_worklist swl
INNER JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
inner join sps_code spsc on spsc.sps_code_key = swl.sps_code_key
INNER JOIN pps pps on pps.pps_key = swl.pps_key
INNER JOIN modality mod on mod.modality_key = pps.modality_key 
where swl.status_key > 90 
and swl.performed_date  between to_date('01/01/2026','DD/MM/YYYY') and to_date('31/03/2026','DD/MM/YYYY')
and ost2.org_structure_key IN (3752, 4160)
group by 
to_char(swl.performed_date,'MM'),
to_char(swl.performed_date,'WW'),
 CASE 
    WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
    WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
    WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
    WHEN ost2.org_structure_key IN (5480, 5520) THEN 'Instituto de la Salud de los Trabajadores'
    WHEN ost2.org_structure_key =  4492 THEN 'Policlínica Manuel Maria Valdes'
    WHEN ost2.org_structure_key =  4560 THEN 'ULAPS Portobelo'
    ELSE ost2.description 
  END,
site_m_tipohorario(swl.performed_date),
site_m_tipoModalidad(substr(swl.modality_type,1,2),upper(spsc.description)),
mod.code,
mod.description,
mod.ae_title






