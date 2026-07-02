WITH lev_unico AS (
    SELECT
        lev.reference_table_pk,
        MAX(lev.value_number) AS value_number
    FROM lookup_extension_val lev
    WHERE lev.lookup_extension_def_key = 1901
    GROUP BY lev.reference_table_pk
),
base_rfm AS (
    SELECT
        CASE 
            WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
            WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
            WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
            WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
            WHEN ost2.org_structure_key = 4492 THEN 'Policlínica Manuel Maria Valdes'
            WHEN ost2.org_structure_key = 4560 THEN 'ULAPS Portobelo'
            ELSE ost2.description
        END AS unidad,
        spsc.code AS codigo_procedimiento,
        pps.description AS procedimiento,
        MAX(swl.performed_date) AS last_order_date,
        COUNT(*) AS count_order,
        SUM(NVL(levu.value_number, 0)) AS sum_amount
    FROM site_worklist swl
    INNER JOIN pps pps
        ON pps.pps_key = swl.pps_key
    INNER JOIN sps_code spsc
        ON spsc.sps_code_key = pps.pps_code_key
    LEFT JOIN lev_unico levu
        ON levu.reference_table_pk = pps.pps_code_key
    INNER JOIN org_structure ost
        ON swl.org_structure_key = ost.org_structure_key
    INNER JOIN org_structure ost2
        ON ost.parent_org_structure_key = ost2.org_structure_key
    WHERE swl.status_key > 90
      AND swl.performed_date >= DATE '2026-01-01'
      AND swl.performed_date <  DATE '2026-04-01'
    GROUP BY
        CASE 
            WHEN ost2.org_structure_key = 5120 THEN 'Policlínica de San Antonio'
            WHEN ost2.org_structure_key IN (4740, 4840) THEN 'Cardiotorácico'
            WHEN ost2.org_structure_key IN (4841, 4842, 4860) THEN 'CENEIMA'
            WHEN ost2.org_structure_key IN (5480, 5520) OR ost.org_structure_key = 5480 THEN 'Instituto de la Salud de los Trabajadores'
            WHEN ost2.org_structure_key = 4492 THEN 'Policlínica Manuel Maria Valdes'
            WHEN ost2.org_structure_key = 4560 THEN 'ULAPS Portobelo'
            ELSE ost2.description
        END,
        spsc.code,
        pps.description
),
rfm_scored AS (
    SELECT
        unidad,
        codigo_procedimiento,
        procedimiento,
        last_order_date,
        count_order,
        sum_amount,

        /* Fecha de corte fija para cierre trimestral */
        TRUNC(DATE '2026-04-01') - TRUNC(last_order_date) AS recency,

        /* Scoring dentro de cada unidad */
        6 - NTILE(5) OVER (
            PARTITION BY unidad
            ORDER BY TRUNC(DATE '2026-04-01') - TRUNC(last_order_date)
        ) AS rfm_recency,

        NTILE(5) OVER (
            PARTITION BY unidad
            ORDER BY count_order
        ) AS rfm_frequency,

        NTILE(5) OVER (
            PARTITION BY unidad
            ORDER BY sum_amount
        ) AS rfm_monetary
    FROM base_rfm
),
rfm_final AS (
    SELECT
        unidad,
        codigo_procedimiento,
        procedimiento,
        last_order_date,
        count_order,
        sum_amount,
        recency,
        rfm_recency,
        rfm_frequency,
        rfm_monetary,

        CEIL((rfm_recency + rfm_frequency + rfm_monetary) / 3) AS rfm_combined_base10,
        ROUND(((rfm_recency + rfm_frequency + rfm_monetary) / 15) * 100, 2) AS rfm_combined_base100,
        TO_CHAR(rfm_recency) || TO_CHAR(rfm_frequency) || TO_CHAR(rfm_monetary) AS rfm_score
    FROM rfm_scored
),
rfm_ejecutivo AS (
    SELECT
        unidad,
        codigo_procedimiento,
        procedimiento,
        last_order_date,
        count_order,
        sum_amount,
        recency,
        rfm_recency,
        rfm_frequency,
        rfm_monetary,
        rfm_combined_base10,
        rfm_combined_base100,
        rfm_score,

        CASE
            WHEN rfm_recency >= 4 AND rfm_frequency >= 4 AND rfm_monetary >= 4 THEN 'Estrella'
            WHEN rfm_recency >= 4 AND rfm_frequency >= 4 THEN 'Frecuente reciente'
            WHEN rfm_frequency >= 4 AND rfm_monetary >= 4 THEN 'Alto volumen / alto valor'
            WHEN rfm_recency >= 4 AND rfm_monetary >= 4 THEN 'Reciente de alto valor'
            WHEN rfm_recency <= 2 AND rfm_frequency >= 4 THEN 'Antes frecuente, hoy dormido'
            WHEN rfm_recency <= 2 AND rfm_monetary >= 4 THEN 'Alto valor dormido'
            WHEN rfm_frequency <= 2 AND rfm_monetary <= 2 THEN 'Ocasional / bajo impacto'
            ELSE 'Intermedio'
        END AS segmento_rfm,

        ROW_NUMBER() OVER (
            PARTITION BY unidad
            ORDER BY rfm_combined_base100 DESC,
                     count_order DESC,
                     sum_amount DESC,
                     procedimiento
        ) AS ranking_unidad,

        ROUND(
            (count_order / NULLIF(SUM(count_order) OVER (PARTITION BY unidad), 0)) * 100,
            2
        ) AS pct_participacion_frecuencia,

        ROUND(
            (sum_amount / NULLIF(SUM(sum_amount) OVER (PARTITION BY unidad), 0)) * 100,
            2
        ) AS pct_participacion_valor
    FROM rfm_final
)
SELECT
    unidad,
    ranking_unidad,
    CASE 
        WHEN ranking_unidad <= 10 THEN 'TOP 10'
        ELSE 'OTROS'
    END AS bandera_top10,
    codigo_procedimiento,
    procedimiento,
    last_order_date,
    count_order,
    sum_amount,
    recency,
    rfm_recency,
    rfm_frequency,
    rfm_monetary,
    rfm_score,
    rfm_combined_base10,
    rfm_combined_base100,
    pct_participacion_frecuencia,
    pct_participacion_valor,
    segmento_rfm
FROM rfm_ejecutivo
ORDER BY
    unidad,
    ranking_unidad,
    procedimiento;


