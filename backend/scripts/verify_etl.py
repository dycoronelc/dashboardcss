"""Verificación rápida post-ETL."""

from sqlalchemy import text

from app.core.database import SessionLocal


def main() -> None:
    db = SessionLocal()
    try:
        facts = db.execute(text("SELECT COUNT(*) FROM analytics.fact_imaging_study")).scalar()
        agg = db.execute(text("SELECT COUNT(*) FROM analytics.agg_daily_operations")).scalar()
        run = db.execute(
            text(
                """
                SELECT status, extracted_count, inserted_count, skipped_count, metadata
                FROM etl.etl_runs
                ORDER BY started_at DESC
                LIMIT 1
                """
            )
        ).mappings().first()
        sample = db.execute(
            text(
                """
                SELECT f.source_site_worklist_key, s.site_name, m.modality_name, st.study_name,
                       pc.patient_class_name, f.performed_at, f.report_turnaround_minutes,
                       f.within_sla, f.procedure_weight
                FROM analytics.fact_imaging_study f
                JOIN analytics.dim_site s ON s.site_id = f.site_id
                LEFT JOIN analytics.dim_modality m ON m.modality_id = f.modality_id
                LEFT JOIN analytics.dim_study st ON st.study_id = f.study_id
                LEFT JOIN analytics.dim_patient_class pc
                  ON pc.patient_class_id = f.patient_class_id
                ORDER BY f.performed_at DESC
                LIMIT 5
                """
            )
        ).mappings().all()

        print(f"Hechos en fact_imaging_study: {facts}")
        print(f"Filas en agg_daily_operations: {agg}")
        print(f"Última corrida ETL: {dict(run)}")
        print("Muestra de estudios:")
        for row in sample:
            print(dict(row))
    finally:
        db.close()


if __name__ == "__main__":
    main()
