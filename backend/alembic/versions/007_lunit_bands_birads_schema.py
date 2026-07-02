"""Tablas Lunit detalladas y BI-RADS mamografía.

Revision ID: 007
Revises: 006
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agg_lunit_band",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("program", sa.String(10), nullable=False),
        sa.Column("band_type", sa.String(20), nullable=False),
        sa.Column("band_label", sa.String(40), nullable=False),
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
        sa.Column(
            "high_risk_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.CheckConstraint(
            "program IN ('MAMAS','CHEST')",
            name="ck_agg_lunit_band_program",
        ),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.PrimaryKeyConstraint(
            "metric_month", "ue_id", "program", "band_type", "band_label"
        ),
        schema="analytics",
    )

    op.create_table(
        "agg_mammography_birads",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("birads_code", sa.String(10), nullable=False),
        sa.Column("birads_description", sa.String(120), nullable=False),
        sa.Column(
            "study_count",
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
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.PrimaryKeyConstraint("metric_month", "ue_id", "birads_code"),
        schema="analytics",
    )


def downgrade() -> None:
    op.drop_table("agg_mammography_birads", schema="analytics")
    op.drop_table("agg_lunit_band", schema="analytics")
