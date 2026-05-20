from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.core.config import Settings, get_settings


def map_site_code(*descriptions: str | None) -> str | None:
    """Resuelve sede desde ost3 (abuelo) u ost2 (padre), según jerarquía RIS."""
    for org_description in descriptions:
        if not org_description:
            continue
        upper = org_description.upper()
        if "COSTA" in upper:
            return "COSTA_DEL_ESTE"
        if "PACIFICA" in upper or "PACÍFICA" in upper or "PUNTA" in upper:
            return "PUNTA_PACIFICA"
    return None


def calculate_minutes(start: datetime | None, end: datetime | None) -> int | None:
    if start is None or end is None:
        return None
    if hasattr(start, "timestamp") and hasattr(end, "timestamp"):
        delta_seconds = end.timestamp() - start.timestamp()
    else:
        delta_seconds = (end - start).total_seconds()
    minutes = int(delta_seconds / 60)
    return minutes if minutes >= 0 else None


def status_group_for_key(status_key: int | None) -> str:
    if status_key is None:
        return "UNKNOWN"
    if status_key == 160:
        return "REPORTED"
    if status_key > 90:
        return "PERFORMED"
    return "OTHER"


def hash_person_key(person_key: str, salt: str) -> str:
    payload = f"{salt}:{person_key}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def normalize_modality_code(code: str | None) -> str:
    if not code or not str(code).strip():
        return "UNKNOWN"
    return str(code).strip().upper()[:20]


@dataclass
class TransformedStudy:
    source_site_worklist_key: str
    source_pps_key: str | None
    site_code: str
    modality_code: str
    modality_name: str
    source_rp_code_key: str | None
    study_name: str
    source_patient_class_key: str | None
    patient_class_name: str
    source_status_key: int
    status_name: str
    status_group: str
    scheduled_on_at: datetime | None
    scheduled_for_at: datetime | None
    performed_at: datetime | None
    approved_at: datetime | None
    source_modality_key: str | None
    equipment_code: str | None
    equipment_name: str | None
    report_version: int | None
    has_addendum: bool
    addendum_count: int
    procedure_weight: Decimal | None
    radiologist_person_key: str | None = None
    radiologist_display_name: str | None = None
    technologist_person_key: str | None = None
    technologist_display_name: str | None = None
    agenda_wait_minutes: int | None = None
    report_turnaround_minutes: int | None = None
    same_day_report: bool | None = None
    skip_reason: str | None = None


@dataclass
class TransformStats:
    transformed: int = 0
    skipped_unknown_site: int = 0
    skipped_missing_key: int = 0
    invalid_tat: int = 0


class StudyTransformer:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def merge_staff(
        self,
        studies: list[dict[str, Any]],
        radiologists: list[dict[str, Any]],
        technologists: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        rad_map = {str(r["source_site_worklist_key"]): r for r in radiologists}
        tech_map = {str(t["source_site_worklist_key"]): t for t in technologists}
        merged: dict[str, dict[str, Any]] = {}
        for row in studies:
            key = str(row["source_site_worklist_key"])
            merged_row = dict(row)
            if key in rad_map:
                merged_row["radiologist_person_key"] = rad_map[key].get("person_key")
                merged_row["radiologist_display_name"] = rad_map[key].get("display_name")
            if key in tech_map:
                merged_row["technologist_person_key"] = tech_map[key].get("person_key")
                merged_row["technologist_display_name"] = tech_map[key].get("display_name")
            merged[key] = merged_row
        return merged

    def transform_row(self, row: dict[str, Any]) -> TransformedStudy | None:
        worklist_key = row.get("source_site_worklist_key")
        if not worklist_key:
            return None

        # ost3 = abuelo (ej. HOSPITAL PUNTA PACIFICA); ost2 = padre intermedio
        site_code = map_site_code(
            row.get("org_grandparent_description"),
            row.get("org_parent_description"),
        )
        if site_code is None:
            return TransformedStudy(
                source_site_worklist_key=str(worklist_key),
                source_pps_key=_str_or_none(row.get("source_pps_key")),
                site_code="UNKNOWN",
                modality_code="UNKNOWN",
                modality_name="Desconocido",
                source_rp_code_key=None,
                study_name="",
                source_patient_class_key=None,
                patient_class_name="",
                source_status_key=0,
                status_name="",
                status_group="UNKNOWN",
                scheduled_on_at=None,
                scheduled_for_at=None,
                performed_at=None,
                approved_at=None,
                source_modality_key=None,
                equipment_code=None,
                equipment_name=None,
                report_version=None,
                has_addendum=False,
                addendum_count=0,
                procedure_weight=None,
                skip_reason="unknown_site",
            )

        modality_code = normalize_modality_code(row.get("modality_code"))
        modality_name = (row.get("modality_name") or modality_code or "Desconocido").strip()
        status_key = int(row.get("source_status_key") or 0)
        status_group = status_group_for_key(status_key)

        scheduled_on = _as_datetime(row.get("scheduled_on_at"))
        scheduled_for = _as_datetime(row.get("scheduled_for_at"))
        performed_at = _as_datetime(row.get("performed_at"))
        approved_at = _as_datetime(row.get("approved_at"))

        agenda_wait = calculate_minutes(scheduled_on, scheduled_for)
        report_tat = calculate_minutes(performed_at, approved_at)
        skip_reason = None
        if performed_at and approved_at and approved_at < performed_at:
            report_tat = None
            skip_reason = "invalid_tat"

        report_version = _int_or_none(row.get("report_version"))
        has_addendum = bool(int(row.get("has_addendum") or 0))
        addendum_count = max(0, (report_version or 1) - 1) if report_version else (1 if has_addendum else 0)

        same_day = None
        if performed_at and approved_at and report_tat is not None:
            same_day = performed_at.date() == approved_at.date()

        weight = row.get("procedure_weight")
        procedure_weight = Decimal(str(weight)) if weight is not None else None

        return TransformedStudy(
            source_site_worklist_key=str(worklist_key),
            source_pps_key=_str_or_none(row.get("source_pps_key")),
            site_code=site_code,
            modality_code=modality_code,
            modality_name=modality_name[:120],
            source_rp_code_key=_str_or_none(row.get("source_rp_code_key")),
            study_name=(row.get("study_name") or "Sin nombre")[:250],
            source_patient_class_key=_str_or_none(row.get("source_patient_class_key")),
            patient_class_name=(row.get("patient_class_name") or "Sin clasificar")[:120],
            source_status_key=status_key,
            status_name=f"Estado {status_key}",
            status_group=status_group,
            scheduled_on_at=scheduled_on,
            scheduled_for_at=scheduled_for,
            performed_at=performed_at,
            approved_at=approved_at,
            source_modality_key=_str_or_none(row.get("source_modality_key")),
            equipment_code=_str_or_none(row.get("equipment_code")),
            equipment_name=_str_or_none(row.get("equipment_name")),
            report_version=report_version,
            has_addendum=has_addendum,
            addendum_count=addendum_count,
            procedure_weight=procedure_weight,
            radiologist_person_key=_str_or_none(row.get("radiologist_person_key")),
            radiologist_display_name=_str_or_none(row.get("radiologist_display_name")),
            technologist_person_key=_str_or_none(row.get("technologist_person_key")),
            technologist_display_name=_str_or_none(row.get("technologist_display_name")),
            agenda_wait_minutes=agenda_wait,
            report_turnaround_minutes=report_tat,
            same_day_report=same_day,
            skip_reason=skip_reason,
        )

    def transform_batch(
        self,
        merged_rows: dict[str, dict[str, Any]],
    ) -> tuple[list[TransformedStudy], TransformStats]:
        stats = TransformStats()
        results: list[TransformedStudy] = []
        for row in merged_rows.values():
            item = self.transform_row(row)
            if item is None:
                stats.skipped_missing_key += 1
                continue
            if item.skip_reason == "unknown_site":
                stats.skipped_unknown_site += 1
                continue
            if item.skip_reason == "invalid_tat":
                stats.invalid_tat += 1
            stats.transformed += 1
            results.append(item)
        return results, stats


def _str_or_none(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


def _as_datetime(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return None
