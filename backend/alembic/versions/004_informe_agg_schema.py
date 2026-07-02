"""Tablas agregadas para secciones del informe CSS (RFM, puntos, tiempos, Lunit).

Revision ID: 004
Revises: 003
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agg_radiologist_points_monthly",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("radiologist_key", sa.String(64), nullable=False),
        sa.Column("radiologist_label", sa.String(120), nullable=False),
        sa.Column(
            "study_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "points_sum",
            sa.Numeric(14, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.PrimaryKeyConstraint("metric_month", "ue_id", "radiologist_key"),
        schema="analytics",
    )

    op.create_table(
        "agg_mammography_timing",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("timing_type", sa.String(20), nullable=False),
        sa.Column("avg_days", sa.Numeric(10, 2)),
        sa.Column(
            "metric_value",
            sa.Numeric(14, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "sample_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.CheckConstraint(
            "timing_type IN ('Agenda','Informe','Total','Productividad')",
            name="ck_agg_mammography_timing_type",
        ),
        sa.PrimaryKeyConstraint("metric_month", "ue_id", "timing_type"),
        schema="analytics",
    )

    op.create_table(
        "agg_rfm_procedure",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("procedure_code", sa.String(40), nullable=False),
        sa.Column("procedure_name", sa.String(200), nullable=False),
        sa.Column("last_order_date", sa.Date()),
        sa.Column(
            "order_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "points_sum",
            sa.Numeric(14, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("r_score", sa.SmallInteger(), nullable=False),
        sa.Column("f_score", sa.SmallInteger(), nullable=False),
        sa.Column("m_score", sa.SmallInteger(), nullable=False),
        sa.Column("combined_score", sa.Numeric(6, 2), nullable=False),
        sa.Column("rfm_code", sa.String(10), nullable=False),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.PrimaryKeyConstraint("metric_month", "ue_id", "procedure_code"),
        schema="analytics",
    )

    op.create_table(
        "agg_lunit_mammography",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("priority_band", sa.String(30), nullable=False),
        sa.Column(
            "performed_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "reported_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("avg_report_days", sa.Numeric(8, 2)),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.PrimaryKeyConstraint("metric_month", "ue_id", "priority_band"),
        schema="analytics",
    )

    op.create_table(
        "agg_lunit_chest",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("priority_band", sa.String(30), nullable=False),
        sa.Column(
            "performed_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "reported_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "high_risk_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.PrimaryKeyConstraint("metric_month", "ue_id", "priority_band"),
        schema="analytics",
    )

    op.create_index(
        "ix_agg_rfm_procedure_ue",
        "agg_rfm_procedure",
        ["metric_month", "ue_id"],
        schema="analytics",
    )


def downgrade() -> None:
    op.drop_index("ix_agg_rfm_procedure_ue", table_name="agg_rfm_procedure", schema="analytics")
    op.drop_table("agg_lunit_chest", schema="analytics")
    op.drop_table("agg_lunit_mammography", schema="analytics")
    op.drop_table("agg_rfm_procedure", schema="analytics")
    op.drop_table("agg_mammography_timing", schema="analytics")
    op.drop_table("agg_radiologist_points_monthly", schema="analytics")
