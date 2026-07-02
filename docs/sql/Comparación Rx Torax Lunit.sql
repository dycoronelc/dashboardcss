SELECT
  TO_CHAR(swl.performed_date, 'YYYY') AS ano,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
  pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) AS Estudio,
  '-' AS prioridad,
  '-' as Fibrosis,
  '-' as Nodulos,
  COUNT(swl.pps_key) AS realizados,
  SUM(CASE WHEN swl.status_key = 160 AND vrt.approved_date between TO_DATE('01/01/2024','DD/MM/YYYY')  AND TO_DATE('28/08/2024','DD/MM/YYYY') THEN 1 ELSE 0 END) AS informados,
  ROUND(AVG(CASE 
    WHEN vrt.approved_date IS NOT NULL THEN vrt.approved_date - swl.performed_date
    ELSE 0
  END), 2) AS dias
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
LEFT JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
WHERE swl.status_key > 90
  AND swl.performed_date between TO_DATE('01/01/2024','DD/MM/YYYY')  AND TO_DATE('28/08/2024','DD/MM/YYYY')  
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Radiología Convencional'
  AND pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) like '%Tórax%'
GROUP BY
  TO_CHAR(swl.performed_date, 'YYYY'),
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)),
  pkgworklist.proceduredescription(swl.sps_id, swl.pps_key)
  
union

SELECT
  TO_CHAR(swl.performed_date, 'YYYY') AS ano,
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
  pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) AS Estudio,
  CASE 
    WHEN spps.RESULTADO_IA between 0 AND 45 THEN '0-45'
    ELSE 'Mayor de 45'
  END AS prioridad,
  CASE 
    WHEN spps.FIBROSIS_IA between 0 AND 45 THEN '0-45'
    ELSE 'Mayor de 45'
  END AS Fibrosis,
  CASE 
    WHEN spps.NODULOS_IA between 0 AND 45 THEN '0-45'
    ELSE 'Mayor de 45'
  END AS Nodulos,
  COUNT(swl.pps_key) AS realizados,
  SUM(CASE WHEN swl.status_key = 160 THEN 1 ELSE 0 END) AS informados,
  ROUND(AVG(CASE 
    WHEN vrt.approved_date IS NOT NULL THEN vrt.approved_date - swl.performed_date
    ELSE 0
  END), 2) AS dias
FROM site_worklist swl
INNER JOIN rp_code rpc ON swl.rp_code_key = rpc.rp_code_key
INNER JOIN site_pps spps ON spps.pps_key = swl.pps_key
LEFT JOIN vwreportingtime160 vrt ON vrt.site_worklist_key = swl.site_worklist_key
WHERE swl.status_key > 90
  AND swl.performed_date between TO_DATE('01/01/2025','DD/MM/YYYY')  AND TO_DATE('28/08/2025','DD/MM/YYYY')  
  AND site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) = 'Radiología Convencional'
  AND pkgworklist.proceduredescription(swl.sps_id, swl.pps_key) like '%Tórax%'
GROUP BY
  TO_CHAR(swl.performed_date, 'YYYY'),
  site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)),
  pkgworklist.proceduredescription(swl.sps_id, swl.pps_key),
  CASE 
    WHEN spps.RESULTADO_IA between 0 AND 45 THEN '0-45'
    ELSE 'Mayor de 45'
  END,
  CASE 
    WHEN spps.FIBROSIS_IA between 0 AND 45 THEN '0-45'
    ELSE 'Mayor de 45'
  END,
  CASE 
    WHEN spps.NODULOS_IA between 0 AND 45 THEN '0-45'
    ELSE 'Mayor de 45'
  END