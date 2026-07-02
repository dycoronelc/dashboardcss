SELECT
    TO_CHAR(swl.performed_date, 'YYYY') AS ano,
    TO_CHAR(swl.performed_date, 'MM') AS mes,
    CASE 
        WHEN ost2.org_structure_key IN (4740, 4840) THEN 4740
        WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 4841
        ELSE ost2.org_structure_key 
    END AS codigo,
    CASE 
        WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
        WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
        WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
        ELSE ost2.description 
    END AS unidad,
    site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)) AS modalidad,
    pc.description AS tipopaciente,
    site_m_tipomodalidadcostos(substr(swl.modality_type,1,2),rpc.description,rpc.code) as ModalidadCostos,
    site_m_tipopacientecostos(pc.code,ordo.code) as TipoPacienteCostos,
    count(swl.pps_key) as Realizados
    FROM site_worklist swl
    inner join org_structure ost on ost.org_structure_key = swl.org_structure_key
    inner join org_structure ost2 on ost2.org_structure_key = ost.parent_org_structure_key
    inner join rp_code rpc on (swl.rp_code_key = rpc.rp_code_key)
    inner join visit vis ON vis.visit_key = swl.visit_key
    inner join patient_class pc ON vis.patient_class_key = pc.patient_class_key
    inner join orders ord on ord.order_key = swl.order_key
    inner join ordering_organization ordo on ordo.ordering_organization_key = ord.ordering_organization_key
	where swl.performed_date >= to_date('01/01/2023','DD/MM/YYYY')
	and swl.status_key > 90
    and pc.patient_class_key IN (1,2,3)
    AND SUBSTR(swl.modality_type,1,2) NOT IN ('IO','PX')
	group by 
	to_char(swl.performed_date,'YYYY'),
	to_char(swl.performed_date,'MM'),
	ost2.org_structure_key,
	ost2.description,
	site_m_tipomodalidad(SUBSTR(swl.modality_type,1,2), UPPER(rpc.description)),
    pc.description,
	site_m_tipomodalidadcostos(substr(swl.modality_type,1,2),rpc.description,rpc.code),
	site_m_tipopacientecostos(pc.code,ordo.code)