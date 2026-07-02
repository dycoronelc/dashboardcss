SELECT
  pkgworklist.primarypatientid(swl.patient_person_key) AS Cedula,
  pkgworklist.fullname(swl.patient_person_key)        AS Nombre,  
  swl.performed_date as Fecha,
  SUBSTR(swl.modality_type,1,2) AS Modalidad,
  pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) AS Estudio,
  swl.status_key as Estado
FROM site_worklist swl
INNER JOIN org_structure ost  ON swl.org_structure_key = ost.org_structure_key
INNER JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
WHERE ost2.org_structure_key IN (4841, 4842, 4860)
and swl.status_key between 100 and 150
and SUBSTR(swl.modality_type,1,2) IN ('CT', 'TC')
and swl.performed_date >= to_date('01/01/2025','DD/MM/YYYY')





