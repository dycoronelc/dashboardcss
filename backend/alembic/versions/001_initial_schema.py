"""Esquema inicial: auth, analytics, etl

Revision ID: 001
Revises:
Create Date: 2026-05-19

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Extensiones y esquemas fuera de la transacción larga de Alembic.
    with op.get_context().autocommit_block():
        op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
        op.execute("CREATE EXTENSION IF NOT EXISTS citext")
        op.execute("CREATE SCHEMA IF NOT EXISTS auth")
        op.execute("CREATE SCHEMA IF NOT EXISTS analytics")
        op.execute("CREATE SCHEMA IF NOT EXISTS etl")

    op.create_table(
        "users",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(40), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "must_change_password", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "role IN ('admin','radiologia_manager','viewer')",
            name="ck_users_role",
        ),
        sa.UniqueConstraint("email"),
        schema="auth",
    )

    op.create_table(
        "user_sessions",
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column(
            "issued_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("user_agent", sa.Text()),
        sa.Column("ip_address", postgresql.INET()),
        sa.ForeignKeyConstraint(["user_id"], ["auth.users.user_id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash"),
        schema="auth",
    )
    op.execute(
        """
        CREATE UNIQUE INDEX ux_one_active_session_per_user
        ON auth.user_sessions (user_id)
        WHERE revoked_at IS NULL
        """
    )

    op.create_table(
        "password_reset_tokens",
        sa.Column(
            "reset_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["auth.users.user_id"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash"),
        schema="auth",
    )

    op.create_table(
        "dim_site",
        sa.Column("site_id", sa.SmallInteger(), autoincrement=True, nullable=False),
        sa.Column("site_code", sa.String(50), nullable=False),
        sa.Column("site_name", sa.String(120), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.PrimaryKeyConstraint("site_id"),
        sa.UniqueConstraint("site_code"),
        schema="analytics",
    )

    op.create_table(
        "dim_modality",
        sa.Column("modality_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("modality_code", sa.String(20), nullable=False),
        sa.Column("modality_name", sa.String(120), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.PrimaryKeyConstraint("modality_id"),
        sa.UniqueConstraint("modality_code"),
        schema="analytics",
    )

    op.create_table(
        "dim_patient_class",
        sa.Column("patient_class_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_key", sa.String(50)),
        sa.Column("patient_class_name", sa.String(120), nullable=False),
        sa.PrimaryKeyConstraint("patient_class_id"),
        sa.UniqueConstraint("source_key"),
        schema="analytics",
    )

    op.create_table(
        "dim_status",
        sa.Column("status_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_status_key", sa.Integer(), nullable=False),
        sa.Column("status_name", sa.String(120), nullable=False),
        sa.Column("status_group", sa.String(60), nullable=False),
        sa.PrimaryKeyConstraint("status_id"),
        sa.UniqueConstraint("source_status_key"),
        schema="analytics",
    )

    op.create_table(
        "dim_study",
        sa.Column("study_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_rp_code_key", sa.String(80)),
        sa.Column("study_code", sa.String(80)),
        sa.Column("study_name", sa.String(250), nullable=False),
        sa.Column("modality_id", sa.Integer()),
        sa.Column("normalized_group", sa.String(120)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.ForeignKeyConstraint(["modality_id"], ["analytics.dim_modality.modality_id"]),
        sa.PrimaryKeyConstraint("study_id"),
        sa.UniqueConstraint("source_rp_code_key"),
        schema="analytics",
    )

    op.create_table(
        "dim_equipment",
        sa.Column("equipment_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_modality_key", sa.String(80)),
        sa.Column("equipment_code", sa.String(80)),
        sa.Column("equipment_name", sa.String(180)),
        sa.Column("site_id", sa.SmallInteger()),
        sa.Column("modality_id", sa.Integer()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.ForeignKeyConstraint(["site_id"], ["analytics.dim_site.site_id"]),
        sa.ForeignKeyConstraint(["modality_id"], ["analytics.dim_modality.modality_id"]),
        sa.PrimaryKeyConstraint("equipment_id"),
        sa.UniqueConstraint("source_modality_key"),
        schema="analytics",
    )

    op.create_table(
        "dim_staff",
        sa.Column("staff_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_person_key_hash", sa.String(64), nullable=False),
        sa.Column("staff_code", sa.String(40)),
        sa.Column("display_name", sa.String(160)),
        sa.Column("staff_type", sa.String(30), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.CheckConstraint(
            "staff_type IN ('RADIOLOGIST','TECHNOLOGIST','OTHER')",
            name="ck_dim_staff_type",
        ),
        sa.PrimaryKeyConstraint("staff_id"),
        sa.UniqueConstraint("source_person_key_hash"),
        schema="analytics",
    )

    op.create_table(
        "fact_imaging_study",
        sa.Column("fact_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("source_site_worklist_key", sa.String(100), nullable=False),
        sa.Column("source_pps_key", sa.String(100)),
        sa.Column("site_id", sa.SmallInteger(), nullable=False),
        sa.Column("modality_id", sa.Integer()),
        sa.Column("study_id", sa.Integer()),
        sa.Column("patient_class_id", sa.Integer()),
        sa.Column("status_id", sa.Integer()),
        sa.Column("equipment_id", sa.Integer()),
        sa.Column("radiologist_id", sa.Integer()),
        sa.Column("technologist_id", sa.Integer()),
        sa.Column("scheduled_on_at", sa.DateTime(timezone=True)),
        sa.Column("scheduled_for_at", sa.DateTime(timezone=True)),
        sa.Column("performed_at", sa.DateTime(timezone=True)),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("last_report_version", sa.Integer()),
        sa.Column("has_addendum", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("addendum_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("agenda_wait_minutes", sa.Integer()),
        sa.Column("report_turnaround_minutes", sa.Integer()),
        sa.Column("same_day_report", sa.Boolean()),
        sa.Column("within_sla", sa.Boolean()),
        sa.Column("sla_minutes", sa.Integer()),
        sa.Column("procedure_weight", sa.Numeric(10, 2)),
        sa.Column("updated_from_source_at", sa.DateTime(timezone=True)),
        sa.Column(
            "loaded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["site_id"], ["analytics.dim_site.site_id"]),
        sa.ForeignKeyConstraint(["modality_id"], ["analytics.dim_modality.modality_id"]),
        sa.ForeignKeyConstraint(["study_id"], ["analytics.dim_study.study_id"]),
        sa.ForeignKeyConstraint(["patient_class_id"], ["analytics.dim_patient_class.patient_class_id"]),
        sa.ForeignKeyConstraint(["status_id"], ["analytics.dim_status.status_id"]),
        sa.ForeignKeyConstraint(["equipment_id"], ["analytics.dim_equipment.equipment_id"]),
        sa.ForeignKeyConstraint(["radiologist_id"], ["analytics.dim_staff.staff_id"]),
        sa.ForeignKeyConstraint(["technologist_id"], ["analytics.dim_staff.staff_id"]),
        sa.PrimaryKeyConstraint("fact_id"),
        sa.UniqueConstraint("source_site_worklist_key"),
        schema="analytics",
    )
    op.create_index(
        "ix_fact_performed_at",
        "fact_imaging_study",
        ["performed_at"],
        schema="analytics",
    )
    op.create_index(
        "ix_fact_approved_at",
        "fact_imaging_study",
        ["approved_at"],
        schema="analytics",
    )
    op.create_index(
        "ix_fact_site_modality_date",
        "fact_imaging_study",
        ["site_id", "modality_id", "performed_at"],
        schema="analytics",
    )
    op.create_index(
        "ix_fact_status",
        "fact_imaging_study",
        ["status_id"],
        schema="analytics",
    )

    op.create_table(
        "agg_daily_operations",
        sa.Column("metric_date", sa.Date(), nullable=False),
        sa.Column("site_id", sa.SmallInteger(), nullable=False),
        sa.Column("modality_id", sa.Integer()),
        sa.Column("patient_class_id", sa.Integer()),
        sa.Column("study_id", sa.Integer()),
        sa.Column("equipment_id", sa.Integer()),
        sa.Column("performed_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("reported_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("scheduled_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("unique_patient_day_count", sa.Integer()),
        sa.Column("avg_agenda_wait_minutes", sa.Numeric(12, 2)),
        sa.Column("avg_report_tat_minutes", sa.Numeric(12, 2)),
        sa.Column("p50_report_tat_minutes", sa.Numeric(12, 2)),
        sa.Column("p75_report_tat_minutes", sa.Numeric(12, 2)),
        sa.Column("p90_report_tat_minutes", sa.Numeric(12, 2)),
        sa.Column("within_sla_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("outside_sla_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("addendum_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("procedure_weight_sum", sa.Numeric(14, 2)),
        sa.ForeignKeyConstraint(["site_id"], ["analytics.dim_site.site_id"]),
        sa.ForeignKeyConstraint(["modality_id"], ["analytics.dim_modality.modality_id"]),
        sa.ForeignKeyConstraint(["patient_class_id"], ["analytics.dim_patient_class.patient_class_id"]),
        sa.ForeignKeyConstraint(["study_id"], ["analytics.dim_study.study_id"]),
        sa.ForeignKeyConstraint(["equipment_id"], ["analytics.dim_equipment.equipment_id"]),
        sa.PrimaryKeyConstraint(
            "metric_date",
            "site_id",
            "modality_id",
            "patient_class_id",
            "study_id",
            "equipment_id",
        ),
        schema="analytics",
    )

    op.create_table(
        "sla_rules",
        sa.Column("sla_rule_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("modality_id", sa.Integer()),
        sa.Column("patient_class_id", sa.Integer()),
        sa.Column("sla_minutes", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.ForeignKeyConstraint(["modality_id"], ["analytics.dim_modality.modality_id"]),
        sa.ForeignKeyConstraint(["patient_class_id"], ["analytics.dim_patient_class.patient_class_id"]),
        sa.PrimaryKeyConstraint("sla_rule_id"),
        schema="analytics",
    )

    op.create_table(
        "etl_runs",
        sa.Column(
            "run_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("job_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("window_start", sa.DateTime(timezone=True)),
        sa.Column("window_end", sa.DateTime(timezone=True)),
        sa.Column("extracted_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("inserted_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("updated_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("skipped_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("error_message", sa.Text()),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.CheckConstraint(
            "status IN ('RUNNING','SUCCESS','FAILED','PARTIAL')",
            name="ck_etl_runs_status",
        ),
        schema="etl",
    )

    op.execute(
        """
        INSERT INTO analytics.dim_site (site_code, site_name)
        VALUES
          ('PUNTA_PACIFICA', 'Punta Pacífica'),
          ('COSTA_DEL_ESTE', 'Costa del Este')
        ON CONFLICT (site_code) DO NOTHING;
        """
    )

    op.execute(
        """
        CREATE OR REPLACE VIEW analytics.vw_dashboard_daily AS
        SELECT
          a.metric_date,
          s.site_name,
          m.modality_name,
          pc.patient_class_name,
          st.study_name,
          eq.equipment_name,
          a.performed_count,
          a.reported_count,
          a.scheduled_count,
          a.avg_agenda_wait_minutes,
          a.avg_report_tat_minutes,
          a.p50_report_tat_minutes,
          a.p75_report_tat_minutes,
          a.p90_report_tat_minutes,
          a.within_sla_count,
          a.outside_sla_count,
          a.addendum_count,
          a.procedure_weight_sum
        FROM analytics.agg_daily_operations a
        JOIN analytics.dim_site s ON s.site_id = a.site_id
        LEFT JOIN analytics.dim_modality m ON m.modality_id = a.modality_id
        LEFT JOIN analytics.dim_patient_class pc ON pc.patient_class_id = a.patient_class_id
        LEFT JOIN analytics.dim_study st ON st.study_id = a.study_id
        LEFT JOIN analytics.dim_equipment eq ON eq.equipment_id = a.equipment_id
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS analytics.vw_dashboard_daily")
    op.drop_table("etl_runs", schema="etl")
    op.drop_table("sla_rules", schema="analytics")
    op.drop_table("agg_daily_operations", schema="analytics")
    op.drop_index("ix_fact_status", table_name="fact_imaging_study", schema="analytics")
    op.drop_index("ix_fact_site_modality_date", table_name="fact_imaging_study", schema="analytics")
    op.drop_index("ix_fact_approved_at", table_name="fact_imaging_study", schema="analytics")
    op.drop_index("ix_fact_performed_at", table_name="fact_imaging_study", schema="analytics")
    op.drop_table("fact_imaging_study", schema="analytics")
    op.drop_table("dim_staff", schema="analytics")
    op.drop_table("dim_equipment", schema="analytics")
    op.drop_table("dim_study", schema="analytics")
    op.drop_table("dim_status", schema="analytics")
    op.drop_table("dim_patient_class", schema="analytics")
    op.drop_table("dim_modality", schema="analytics")
    op.drop_table("dim_site", schema="analytics")
    op.drop_table("password_reset_tokens", schema="auth")
    op.execute("DROP INDEX IF EXISTS auth.ux_one_active_session_per_user")
    op.drop_table("user_sessions", schema="auth")
    op.drop_table("users", schema="auth")
    op.execute("DROP SCHEMA IF EXISTS etl CASCADE")
    op.execute("DROP SCHEMA IF EXISTS analytics CASCADE")
    op.execute("DROP SCHEMA IF EXISTS auth CASCADE")
