"""Normaliza agregados del informe a granularidad mensual.

Revision ID: 005
Revises: 004
"""

from typing import Sequence, Union

from alembic import op

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Reagrega los datos diarios existentes para evitar duplicados al cambiar la PK.
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS analytics.agg_shift_production_monthly_tmp AS
        SELECT
          date_trunc('month', metric_date)::date AS metric_month,
          ue_id,
          shift_code,
          modality_id,
          norm_modality_id,
          SUM(performed_count)::integer AS performed_count,
          SUM(reported_count)::integer AS reported_count,
          SUM(points_sum)::numeric(14,2) AS points_sum,
          MAX(active_equipment_count)::integer AS active_equipment_count,
          MAX(active_technologist_count)::integer AS active_technologist_count,
          MAX(active_radiologist_count)::integer AS active_radiologist_count
        FROM analytics.agg_shift_production
        GROUP BY
          date_trunc('month', metric_date)::date,
          ue_id,
          shift_code,
          modality_id,
          norm_modality_id
        """
    )
    op.execute("DROP TABLE analytics.agg_shift_production")
    op.execute("ALTER TABLE analytics.agg_shift_production_monthly_tmp RENAME TO agg_shift_production")
    op.execute(
        """
        ALTER TABLE analytics.agg_shift_production
          ALTER COLUMN metric_month SET NOT NULL,
          ALTER COLUMN ue_id SET NOT NULL,
          ALTER COLUMN shift_code SET NOT NULL,
          ALTER COLUMN modality_id SET NOT NULL,
          ALTER COLUMN performed_count SET DEFAULT 0,
          ALTER COLUMN reported_count SET DEFAULT 0,
          ALTER COLUMN points_sum SET DEFAULT 0,
          ALTER COLUMN active_equipment_count SET DEFAULT 0,
          ALTER COLUMN active_technologist_count SET DEFAULT 0,
          ALTER COLUMN active_radiologist_count SET DEFAULT 0,
          ADD CONSTRAINT agg_shift_production_pkey
            PRIMARY KEY (metric_month, ue_id, shift_code, modality_id),
          ADD CONSTRAINT agg_shift_production_ue_id_fkey
            FOREIGN KEY (ue_id) REFERENCES analytics.dim_executing_unit(ue_id),
          ADD CONSTRAINT agg_shift_production_modality_id_fkey
            FOREIGN KEY (modality_id) REFERENCES analytics.dim_modality(modality_id),
          ADD CONSTRAINT agg_shift_production_norm_modality_id_fkey
            FOREIGN KEY (norm_modality_id) REFERENCES analytics.dim_norm_modality(norm_modality_id)
        """
    )
    op.execute(
        """
        CREATE INDEX ix_agg_shift_production_month_ue
          ON analytics.agg_shift_production (metric_month, ue_id)
        """
    )

    op.execute("DROP INDEX IF EXISTS analytics.ix_agg_rfm_procedure_ue")
    op.execute(
        """
        CREATE TABLE analytics.agg_rfm_procedure_monthly_tmp AS
        SELECT DISTINCT ON (date_trunc('month', as_of_date)::date, ue_id, procedure_code)
          date_trunc('month', as_of_date)::date AS metric_month,
          ue_id,
          procedure_code,
          procedure_name,
          last_order_date,
          order_count,
          points_sum,
          r_score,
          f_score,
          m_score,
          combined_score,
          rfm_code
        FROM analytics.agg_rfm_procedure
        ORDER BY date_trunc('month', as_of_date)::date, ue_id, procedure_code, as_of_date DESC
        """
    )
    op.execute("DROP TABLE analytics.agg_rfm_procedure")
    op.execute("ALTER TABLE analytics.agg_rfm_procedure_monthly_tmp RENAME TO agg_rfm_procedure")
    op.execute(
        """
        ALTER TABLE analytics.agg_rfm_procedure
          ALTER COLUMN metric_month SET NOT NULL,
          ALTER COLUMN ue_id SET NOT NULL,
          ALTER COLUMN procedure_code SET NOT NULL,
          ALTER COLUMN procedure_name SET NOT NULL,
          ALTER COLUMN order_count SET NOT NULL,
          ALTER COLUMN points_sum SET NOT NULL,
          ALTER COLUMN r_score SET NOT NULL,
          ALTER COLUMN f_score SET NOT NULL,
          ALTER COLUMN m_score SET NOT NULL,
          ALTER COLUMN combined_score SET NOT NULL,
          ALTER COLUMN rfm_code SET NOT NULL,
          ADD CONSTRAINT agg_rfm_procedure_ue_id_fkey
            FOREIGN KEY (ue_id) REFERENCES analytics.dim_executing_unit(ue_id),
          ADD CONSTRAINT agg_rfm_procedure_pkey PRIMARY KEY (metric_month, ue_id, procedure_code)
        """
    )
    op.execute(
        """
        CREATE INDEX ix_agg_rfm_procedure_ue
          ON analytics.agg_rfm_procedure (metric_month, ue_id)
        """
    )

    _replace_lunit_table("agg_lunit_mammography", extra_columns="avg_report_days")
    _replace_lunit_table("agg_lunit_chest", extra_columns="high_risk_count")


def _replace_lunit_table(table: str, *, extra_columns: str) -> None:
    op.execute(
        f"""
        CREATE TABLE analytics.{table}_monthly_tmp AS
        SELECT
          date_trunc('month', period_start)::date AS metric_month,
          ue_id,
          priority_band,
          SUM(performed_count)::integer AS performed_count,
          SUM(reported_count)::integer AS reported_count,
          {'AVG(avg_report_days)::numeric(8,2) AS avg_report_days' if extra_columns == 'avg_report_days' else 'SUM(high_risk_count)::integer AS high_risk_count'}
        FROM analytics.{table}
        GROUP BY date_trunc('month', period_start)::date, ue_id, priority_band
        """
    )
    op.execute(f"DROP TABLE analytics.{table}")
    op.execute(f"ALTER TABLE analytics.{table}_monthly_tmp RENAME TO {table}")
    op.execute(
        f"""
        ALTER TABLE analytics.{table}
          ALTER COLUMN metric_month SET NOT NULL,
          ALTER COLUMN ue_id SET NOT NULL,
          ALTER COLUMN priority_band SET NOT NULL,
          ALTER COLUMN performed_count SET NOT NULL,
          ALTER COLUMN reported_count SET NOT NULL,
          ALTER COLUMN performed_count SET DEFAULT 0,
          ALTER COLUMN reported_count SET DEFAULT 0,
          {'ALTER COLUMN high_risk_count SET NOT NULL,' if extra_columns == 'high_risk_count' else ''}
          {'ALTER COLUMN high_risk_count SET DEFAULT 0,' if extra_columns == 'high_risk_count' else ''}
          ADD CONSTRAINT {table}_pkey PRIMARY KEY (metric_month, ue_id, priority_band),
          ADD CONSTRAINT {table}_ue_id_fkey
            FOREIGN KEY (ue_id) REFERENCES analytics.dim_executing_unit(ue_id)
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS analytics.ix_agg_shift_production_month_ue")
    op.execute("ALTER TABLE analytics.agg_shift_production RENAME COLUMN metric_month TO metric_date")
    op.execute(
        """
        CREATE INDEX ix_agg_shift_production_date_ue
          ON analytics.agg_shift_production (metric_date, ue_id)
        """
    )

    op.execute("DROP INDEX IF EXISTS analytics.ix_agg_rfm_procedure_ue")
    op.execute("ALTER TABLE analytics.agg_rfm_procedure DROP CONSTRAINT IF EXISTS agg_rfm_procedure_pkey")
    op.execute("ALTER TABLE analytics.agg_rfm_procedure RENAME COLUMN metric_month TO as_of_date")
    op.execute(
        """
        ALTER TABLE analytics.agg_rfm_procedure
          ADD CONSTRAINT agg_rfm_procedure_pkey PRIMARY KEY (as_of_date, ue_id, procedure_code)
        """
    )
    op.execute(
        """
        CREATE INDEX ix_agg_rfm_procedure_ue
          ON analytics.agg_rfm_procedure (as_of_date, ue_id)
        """
    )

    # Downgrade conserva el mes como period_start/period_end para mantener los datos agregados.
    op.execute("ALTER TABLE analytics.agg_lunit_mammography RENAME COLUMN metric_month TO period_start")
    op.execute("ALTER TABLE analytics.agg_lunit_mammography ADD COLUMN period_end date")
    op.execute("UPDATE analytics.agg_lunit_mammography SET period_end = (period_start + interval '1 month - 1 day')::date")
    op.execute("ALTER TABLE analytics.agg_lunit_mammography ALTER COLUMN period_end SET NOT NULL")

    op.execute("ALTER TABLE analytics.agg_lunit_chest RENAME COLUMN metric_month TO period_start")
    op.execute("ALTER TABLE analytics.agg_lunit_chest ADD COLUMN period_end date")
    op.execute("UPDATE analytics.agg_lunit_chest SET period_end = (period_start + interval '1 month - 1 day')::date")
    op.execute("ALTER TABLE analytics.agg_lunit_chest ALTER COLUMN period_end SET NOT NULL")
