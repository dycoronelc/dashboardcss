from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DimSite(Base):
    __tablename__ = "dim_site"
    __table_args__ = {"schema": "analytics"}

    site_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    site_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    site_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DimModality(Base):
    __tablename__ = "dim_modality"
    __table_args__ = {"schema": "analytics"}

    modality_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    modality_code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    modality_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DimPatientClass(Base):
    __tablename__ = "dim_patient_class"
    __table_args__ = {"schema": "analytics"}

    patient_class_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_key: Mapped[str | None] = mapped_column(String(50), unique=True)
    patient_class_name: Mapped[str] = mapped_column(String(120), nullable=False)


class DimStatus(Base):
    __tablename__ = "dim_status"
    __table_args__ = {"schema": "analytics"}

    status_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_status_key: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    status_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status_group: Mapped[str] = mapped_column(String(60), nullable=False)


class DimStudy(Base):
    __tablename__ = "dim_study"
    __table_args__ = {"schema": "analytics"}

    study_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_rp_code_key: Mapped[str | None] = mapped_column(String(80), unique=True)
    study_code: Mapped[str | None] = mapped_column(String(80))
    study_name: Mapped[str] = mapped_column(String(250), nullable=False)
    modality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_modality.modality_id")
    )
    normalized_group: Mapped[str | None] = mapped_column(String(120))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DimEquipment(Base):
    __tablename__ = "dim_equipment"
    __table_args__ = {"schema": "analytics"}

    equipment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_modality_key: Mapped[str | None] = mapped_column(String(80), unique=True)
    equipment_code: Mapped[str | None] = mapped_column(String(80))
    equipment_name: Mapped[str | None] = mapped_column(String(180))
    site_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("analytics.dim_site.site_id")
    )
    modality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_modality.modality_id")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DimStaff(Base):
    __tablename__ = "dim_staff"
    __table_args__ = (
        CheckConstraint(
            "staff_type IN ('RADIOLOGIST','TECHNOLOGIST','OTHER')",
            name="ck_dim_staff_type",
        ),
        {"schema": "analytics"},
    )

    staff_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_person_key_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    staff_code: Mapped[str | None] = mapped_column(String(40))
    display_name: Mapped[str | None] = mapped_column(String(160))
    staff_type: Mapped[str] = mapped_column(String(30), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class FactImagingStudy(Base):
    __tablename__ = "fact_imaging_study"
    __table_args__ = {"schema": "analytics"}

    fact_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_site_worklist_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    source_pps_key: Mapped[str | None] = mapped_column(String(100))
    site_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("analytics.dim_site.site_id"), nullable=False
    )
    modality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_modality.modality_id")
    )
    study_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("analytics.dim_study.study_id"))
    patient_class_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_patient_class.patient_class_id")
    )
    status_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_status.status_id")
    )
    equipment_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_equipment.equipment_id")
    )
    radiologist_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_staff.staff_id")
    )
    technologist_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_staff.staff_id")
    )
    scheduled_on_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scheduled_for_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    performed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_report_version: Mapped[int | None] = mapped_column(Integer)
    has_addendum: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    addendum_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    agenda_wait_minutes: Mapped[int | None] = mapped_column(Integer)
    report_turnaround_minutes: Mapped[int | None] = mapped_column(Integer)
    same_day_report: Mapped[bool | None] = mapped_column(Boolean)
    within_sla: Mapped[bool | None] = mapped_column(Boolean)
    sla_minutes: Mapped[int | None] = mapped_column(Integer)
    procedure_weight: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    updated_from_source_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    loaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class AggDailyOperations(Base):
    __tablename__ = "agg_daily_operations"
    __table_args__ = {"schema": "analytics"}

    metric_date: Mapped[date] = mapped_column(Date, primary_key=True)
    site_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("analytics.dim_site.site_id"), primary_key=True
    )
    modality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_modality.modality_id"), primary_key=True
    )
    patient_class_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_patient_class.patient_class_id"), primary_key=True
    )
    study_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_study.study_id"), primary_key=True
    )
    equipment_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_equipment.equipment_id"), primary_key=True
    )
    performed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scheduled_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unique_patient_day_count: Mapped[int | None] = mapped_column(Integer)
    avg_agenda_wait_minutes: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    avg_report_tat_minutes: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    p50_report_tat_minutes: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    p75_report_tat_minutes: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    p90_report_tat_minutes: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    within_sla_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    outside_sla_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    addendum_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    procedure_weight_sum: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))


class SlaRule(Base):
    __tablename__ = "sla_rules"
    __table_args__ = {"schema": "analytics"}

    sla_rule_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    modality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_modality.modality_id")
    )
    patient_class_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_patient_class.patient_class_id")
    )
    sla_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DimExecutingUnit(Base):
    __tablename__ = "dim_executing_unit"
    __table_args__ = (
        CheckConstraint(
            "unit_type IN ('HOSPITAL','POLICLINICA','ULAPS','OTHER')",
            name="ck_dim_executing_unit_type",
        ),
        {"schema": "analytics"},
    )

    ue_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_org_key: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    ue_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    ue_name: Mapped[str] = mapped_column(String(180), nullable=False)
    unit_type: Mapped[str] = mapped_column(String(20), nullable=False)
    shifts_enabled: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    province: Mapped[str | None] = mapped_column(String(80))
    city: Mapped[str | None] = mapped_column(String(80))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DimNormModality(Base):
    __tablename__ = "dim_norm_modality"
    __table_args__ = {"schema": "analytics"}

    norm_modality_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    norm_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    norm_name: Mapped[str] = mapped_column(String(120), nullable=False)
    equipment_studies_per_hour: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    physician_studies_per_hour: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    technologist_studies_per_hour: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    physician_points_per_hour: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    technologist_points_per_hour: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    shift_hours: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False, default=Decimal("8"))
    capacity_factor: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), nullable=False, default=Decimal("0.80")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class DimModalityNormMap(Base):
    __tablename__ = "dim_modality_norm_map"
    __table_args__ = {"schema": "analytics"}

    map_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    modality_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_modality.modality_id"), unique=True, nullable=False
    )
    norm_modality_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_norm_modality.norm_modality_id"), nullable=False
    )
    match_rule: Mapped[str | None] = mapped_column(String(120))


class FactCapacityMonthlySnapshot(Base):
    __tablename__ = "fact_capacity_monthly_snapshot"
    __table_args__ = {"schema": "analytics"}

    snapshot_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    active_equipment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_technologist_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_radiologist_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    loaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AggShiftProduction(Base):
    __tablename__ = "agg_shift_production"
    __table_args__ = {"schema": "analytics"}

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    shift_code: Mapped[str] = mapped_column(String(20), primary_key=True)
    modality_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_modality.modality_id"), primary_key=True
    )
    norm_modality_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("analytics.dim_norm_modality.norm_modality_id")
    )
    performed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points_sum: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    active_equipment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_technologist_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    active_radiologist_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class AggRadiologistPointsMonthly(Base):
    __tablename__ = "agg_radiologist_points_monthly"
    __table_args__ = {"schema": "analytics"}

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    radiologist_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    radiologist_label: Mapped[str] = mapped_column(String(120), nullable=False)
    study_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points_sum: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)


class AggMammographyTiming(Base):
    __tablename__ = "agg_mammography_timing"
    __table_args__ = (
        CheckConstraint(
            "timing_type IN ('Agenda','Informe','Total','Productividad')",
            name="ck_agg_mammography_timing_type",
        ),
        {"schema": "analytics"},
    )

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    timing_type: Mapped[str] = mapped_column(String(20), primary_key=True)
    avg_days: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    metric_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class AggRfmProcedure(Base):
    __tablename__ = "agg_rfm_procedure"
    __table_args__ = {"schema": "analytics"}

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    procedure_code: Mapped[str] = mapped_column(String(40), primary_key=True)
    procedure_name: Mapped[str] = mapped_column(String(200), nullable=False)
    last_order_date: Mapped[date | None] = mapped_column(Date)
    order_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points_sum: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    r_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    f_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    m_score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    combined_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    rfm_code: Mapped[str] = mapped_column(String(10), nullable=False)


class AggRfmRadiologist(Base):
    __tablename__ = "agg_rfm_radiologist"
    __table_args__ = {"schema": "analytics"}

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    radiologist_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    radiologist_label: Mapped[str] = mapped_column(String(120), nullable=False)
    last_report_date: Mapped[date | None] = mapped_column(Date)
    study_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points_sum: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)


class AggLunitMammography(Base):
    __tablename__ = "agg_lunit_mammography"
    __table_args__ = {"schema": "analytics"}

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    priority_band: Mapped[str] = mapped_column(String(30), primary_key=True)
    performed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_report_days: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))


class AggLunitChest(Base):
    __tablename__ = "agg_lunit_chest"
    __table_args__ = {"schema": "analytics"}

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    priority_band: Mapped[str] = mapped_column(String(30), primary_key=True)
    performed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    high_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class AggLunitBand(Base):
    """Agregados Lunit por programa (mamas/tórax) y tipo de banda IA."""

    __tablename__ = "agg_lunit_band"
    __table_args__ = (
        CheckConstraint("program IN ('MAMAS','CHEST')", name="ck_agg_lunit_band_program"),
        {"schema": "analytics"},
    )

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    program: Mapped[str] = mapped_column(String(10), primary_key=True)
    band_type: Mapped[str] = mapped_column(String(20), primary_key=True)
    band_label: Mapped[str] = mapped_column(String(40), primary_key=True)
    performed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_report_days: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    high_risk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class AggMammographyBirads(Base):
    __tablename__ = "agg_mammography_birads"
    __table_args__ = {"schema": "analytics"}

    metric_month: Mapped[date] = mapped_column(Date, primary_key=True)
    ue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("analytics.dim_executing_unit.ue_id"), primary_key=True
    )
    birads_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    birads_description: Mapped[str] = mapped_column(String(120), nullable=False)
    study_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
