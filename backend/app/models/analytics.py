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
