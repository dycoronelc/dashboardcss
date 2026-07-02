"""Tabla agregada RFM por radiólogo.

Revision ID: 006
Revises: 005
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agg_rfm_radiologist",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("radiologist_key", sa.String(64), nullable=False),
        sa.Column("radiologist_label", sa.String(120), nullable=False),
        sa.Column("last_report_date", sa.Date()),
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


def downgrade() -> None:
    op.drop_table("agg_rfm_radiologist", schema="analytics")
