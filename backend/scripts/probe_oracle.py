"""Diagnóstico de tablas Oracle accesibles para el ETL."""

from app.etl.oracle_client import OracleClient

TABLES = [
    "SITE_WORKLIST",
    "ORG_STRUCTURE",
    "RP_CODE",
    "VISIT",
    "PATIENT_CLASS",
    "SPS",
    "VWREPORTINGTIME160",
    "PPS",
    "MODALITY",
    "LOOKUP_EXTENSION_VAL",
    "REPORT",
    "PAN_REPORT_MAX_VERSION",
    "PPS_PERSON_REFERENCE",
    "RESOURCE_ID",
    "PERSON",
]


def main() -> None:
    client = OracleClient()
    print("Ping:", client.ping())
    for name in TABLES:
        try:
            client.fetch_all(f"SELECT COUNT(*) AS cnt FROM {name} WHERE ROWNUM = 1")
            print(f"OK  {name}")
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {name}: {str(exc)[:80]}")

    try:
        client.fetch_all("SELECT site_m_tipomodalidad('CT', 'TEST') AS x FROM DUAL")
        print("OK  site_m_tipomodalidad()")
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL site_m_tipomodalidad: {str(exc)[:80]}")

    views = client.fetch_all(
        """
        SELECT view_name FROM user_views
        WHERE UPPER(view_name) LIKE '%REPORT%TIME%'
           OR UPPER(view_name) LIKE '%REPORTING%'
        ORDER BY view_name
        """
    )
    print("Reporting views:", [v["view_name"] for v in views])

    for vname in ["VWREPORTINGTIME", "VWREPORTINGTIME160", "VW_REPORTING_TIME_160"]:
        try:
            client.fetch_all(f"SELECT COUNT(*) AS c FROM {vname} WHERE ROWNUM=1")
            print(f"OK view {vname}")
        except Exception as exc:  # noqa: BLE001
            print(f"NO {vname}: {str(exc)[:60]}")

    # approved_date desde report
    try:
        r = client.fetch_all(
            """
            SELECT COUNT(*) AS c FROM site_worklist swl
            JOIN report rep ON rep.report_key = swl.report_key
            WHERE ROWNUM = 1
            """
        )
        print("OK approved via report:", r)
    except Exception as exc:  # noqa: BLE001
        print("report join:", str(exc)[:80])

    for vname in ["VWREPORTINGTIME1", "VWREPORTINGTIME2", "VWREPORTINGTIME3"]:
        cols = client.fetch_all(
            f"""
            SELECT column_name FROM user_tab_columns
            WHERE table_name = '{vname}' ORDER BY column_id
            """
        )
        print(vname, "columns:", [c["column_name"] for c in cols])

    cnt = client.fetch_all(
        """
        SELECT COUNT(*) AS cnt FROM site_worklist swl
        WHERE swl.status_key > 90
          AND swl.performed_date >= SYSDATE - 45
          AND SUBSTR(swl.modality_type, 1, 2) NOT IN ('IO', 'PX')
        """
    )
    print("Studies last 45 days:", cnt)

    from datetime import datetime, timedelta
    from app.core.config import get_settings
    from app.etl import queries

    settings = get_settings()
    end = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=45)
    sql = queries.build_studies_sql(
        settings.excluded_modality_codes,
        settings.oracle_reporting_view_safe,
        settings.patient_class_keys,
    )
    _, mod_p = queries.build_modality_filter(settings.excluded_modality_codes)
    _, pc_p = queries.build_patient_class_filter(settings.patient_class_keys)
    params = {"window_start": start, "window_end": end, **mod_p, **pc_p}
    rows = client.fetch_all(f"SELECT COUNT(*) AS cnt FROM ({sql}) q", params)
    print("Full ETL query count:", rows)

    rows2 = client.fetch_all(
        """
        SELECT COUNT(*) AS cnt FROM site_worklist swl
        INNER JOIN visit vis ON swl.visit_key = vis.visit_key
        INNER JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
        WHERE swl.status_key > 90
          AND swl.performed_date >= :window_start
          AND swl.performed_date < :window_end
          AND pc.patient_class_key IN (1, 2, 3)
        """,
        {"window_start": start, "window_end": end},
    )
    print("With patient_class filter:", rows2)

    sample = client.fetch_all(
        """
        SELECT swl.performed_date, swl.status_key, pc.patient_class_key
        FROM site_worklist swl
        LEFT JOIN visit vis ON swl.visit_key = vis.visit_key
        LEFT JOIN patient_class pc ON vis.patient_class_key = pc.patient_class_key
        WHERE swl.status_key > 90
          AND swl.performed_date >= SYSDATE - 120
          AND ROWNUM <= 10
        ORDER BY swl.performed_date DESC
        """
    )
    print("Sample performed_date:", sample)
    print("Window:", start, end)

    sites = client.fetch_all(
        f"SELECT DISTINCT org_unit_description FROM ({sql}) WHERE ROWNUM <= 20",
        params,
    )
    print("Org units in extract:", sites)

    hierarchy = client.fetch_all(
        """
        SELECT
          swl.site_worklist_key,
          ost.org_structure_key AS child_key,
          ost.description AS child_desc,
          ost2.org_structure_key AS parent_key,
          ost2.description AS parent_desc,
          ost3.org_structure_key AS grand_key,
          ost3.description AS grand_desc
        FROM site_worklist swl
        JOIN org_structure ost ON swl.org_structure_key = ost.org_structure_key
        LEFT JOIN org_structure ost2 ON ost.parent_org_structure_key = ost2.org_structure_key
        LEFT JOIN org_structure ost3 ON ost2.parent_org_structure_key = ost3.org_structure_key
        WHERE swl.performed_date >= SYSDATE - 45
          AND ROWNUM <= 5
        """
    )
    print("Org hierarchy sample:", hierarchy)


if __name__ == "__main__":
    main()
