"""Esquema analítico CSS: UE, normas de capacidad y producción por turno.

Revision ID: 003
Revises: 002
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "dim_executing_unit",
        sa.Column("ue_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_org_key", sa.Integer(), nullable=False),
        sa.Column("ue_code", sa.String(50), nullable=False),
        sa.Column("ue_name", sa.String(180), nullable=False),
        sa.Column("unit_type", sa.String(20), nullable=False),
        sa.Column(
            "shifts_enabled",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[\"MORNING\"]'::jsonb"),
        ),
        sa.Column("province", sa.String(80)),
        sa.Column("city", sa.String(80)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.CheckConstraint(
            "unit_type IN ('HOSPITAL','POLICLINICA','ULAPS','OTHER')",
            name="ck_dim_executing_unit_type",
        ),
        sa.PrimaryKeyConstraint("ue_id"),
        sa.UniqueConstraint("source_org_key"),
        sa.UniqueConstraint("ue_code"),
        schema="analytics",
    )

    op.create_table(
        "dim_norm_modality",
        sa.Column("norm_modality_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("norm_code", sa.String(40), nullable=False),
        sa.Column("norm_name", sa.String(120), nullable=False),
        sa.Column("equipment_studies_per_hour", sa.Numeric(8, 2), nullable=False),
        sa.Column("physician_studies_per_hour", sa.Numeric(8, 2), nullable=False),
        sa.Column("technologist_studies_per_hour", sa.Numeric(8, 2), nullable=False),
        sa.Column("physician_points_per_hour", sa.Numeric(8, 2), nullable=False),
        sa.Column("technologist_points_per_hour", sa.Numeric(8, 2), nullable=False),
        sa.Column(
            "shift_hours",
            sa.Numeric(4, 2),
            nullable=False,
            server_default=sa.text("8"),
        ),
        sa.Column(
            "capacity_factor",
            sa.Numeric(4, 3),
            nullable=False,
            server_default=sa.text("0.80"),
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.PrimaryKeyConstraint("norm_modality_id"),
        sa.UniqueConstraint("norm_code"),
        schema="analytics",
    )

    op.create_table(
        "dim_modality_norm_map",
        sa.Column("map_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("modality_id", sa.Integer(), nullable=False),
        sa.Column("norm_modality_id", sa.Integer(), nullable=False),
        sa.Column("match_rule", sa.String(120)),
        sa.ForeignKeyConstraint(["modality_id"], ["analytics.dim_modality.modality_id"]),
        sa.ForeignKeyConstraint(
            ["norm_modality_id"],
            ["analytics.dim_norm_modality.norm_modality_id"],
        ),
        sa.PrimaryKeyConstraint("map_id"),
        sa.UniqueConstraint("modality_id"),
        schema="analytics",
    )

    op.create_table(
        "fact_capacity_monthly_snapshot",
        sa.Column("snapshot_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column(
            "active_equipment_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "active_technologist_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "active_radiologist_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "loaded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.PrimaryKeyConstraint("snapshot_month", "ue_id"),
        schema="analytics",
    )

    op.create_table(
        "agg_shift_production",
        sa.Column("metric_month", sa.Date(), nullable=False),
        sa.Column("ue_id", sa.Integer(), nullable=False),
        sa.Column("shift_code", sa.String(20), nullable=False),
        sa.Column("modality_id", sa.Integer(), nullable=False),
        sa.Column("norm_modality_id", sa.Integer()),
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
            "points_sum",
            sa.Numeric(14, 2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "active_equipment_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "active_technologist_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "active_radiologist_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.ForeignKeyConstraint(["ue_id"], ["analytics.dim_executing_unit.ue_id"]),
        sa.ForeignKeyConstraint(["modality_id"], ["analytics.dim_modality.modality_id"]),
        sa.ForeignKeyConstraint(
            ["norm_modality_id"],
            ["analytics.dim_norm_modality.norm_modality_id"],
        ),
        sa.PrimaryKeyConstraint("metric_month", "ue_id", "shift_code", "modality_id"),
        schema="analytics",
    )

    op.create_index(
        "ix_agg_shift_production_month_ue",
        "agg_shift_production",
        ["metric_month", "ue_id"],
        schema="analytics",
    )

    _seed_norm_modalities()


def _seed_norm_modalities() -> None:
    op.execute(
        """
        INSERT INTO analytics.dim_norm_modality (
          norm_code, norm_name,
          equipment_studies_per_hour, physician_studies_per_hour,
          technologist_studies_per_hour, physician_points_per_hour,
          technologist_points_per_hour
        ) VALUES
          ('RX_RUTINA', 'Radiología rutina', 8.5, 12.5, 8.5, 12.5, 9.0),
          ('RX_CONTRASTADA', 'Radiología contrastada', 3.0, 5.0, 3.0, 50.0, 30.0),
          ('FLUOROSCOPIA', 'Fluoroscopía', 1.75, 1.75, 1.75, 17.0, 17.0),
          ('US_GENERAL', 'Ultrasonido general', 3.0, 3.0, 3.0, 15.0, 18.0),
          ('US_VASCULAR', 'Ultrasonido vascular', 1.5, 1.25, 1.5, 15.0, 17.0),
          ('MAMOGRAFIA', 'Mamografía', 2.88, 3.5, 2.88, 21.0, 17.0),
          ('TC_NEURO', 'Tomografía neuroimagen', 4.0, 4.0, 3.0, 25.0, 20.0),
          ('TC_CORPORAL', 'Tomografía imagen corporal', 3.0, 2.6, 3.0, 25.0, 25.0),
          ('RM', 'Resonancia magnética', 1.5, 2.5, 2.5, 25.0, 25.0),
          ('MEDICINA_NUCLEAR', 'Medicina nuclear', 2.66, 7.0, 2.66, 60.0, 25.0),
          ('HEMODINAMIA', 'Hemodinámica', 1.0, 1.0, 1.0, 10.0, 10.0),
          ('RX_VASCULAR_INTERV', 'Radiología vascular e intervencionista', 1.0, 1.25, 1.0, 20.0, 20.0),
          ('DENSITOMETRIA', 'Densitometría ósea', 3.0, 12.0, 8.0, 24.0, 16.0),
          ('GENERICO', 'Genérico / sin clasificar', 3.0, 3.0, 3.0, 15.0, 15.0)
        ON CONFLICT (norm_code) DO NOTHING
        """
    )


def downgrade() -> None:
    op.drop_index("ix_agg_shift_production_month_ue", table_name="agg_shift_production", schema="analytics")
    op.drop_table("agg_shift_production", schema="analytics")
    op.drop_table("fact_capacity_monthly_snapshot", schema="analytics")
    op.drop_table("dim_modality_norm_map", schema="analytics")
    op.drop_table("dim_norm_modality", schema="analytics")
    op.drop_table("dim_executing_unit", schema="analytics")
