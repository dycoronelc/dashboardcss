from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.etl.dimensions import DimensionRegistry
from app.etl.transformers import TransformedStudy
from app.models.analytics import FactImagingStudy


class FactLoader:
    def __init__(
        self,
        db: Session,
        registry: DimensionRegistry,
        settings: Settings | None = None,
    ) -> None:
        self.db = db
        self.registry = registry
        self.settings = settings or get_settings()

    def _build_row(self, study: TransformedStudy) -> dict:
        ids = self.registry.resolve_fact_ids(study)
        now = datetime.now(UTC)
        return {
            "source_site_worklist_key": study.source_site_worklist_key,
            "source_pps_key": study.source_pps_key,
            "site_id": ids["site_id"],
            "modality_id": ids["modality_id"],
            "patient_class_id": ids["patient_class_id"],
            "status_id": ids["status_id"],
            "study_id": ids["study_id"],
            "equipment_id": ids["equipment_id"],
            "radiologist_id": ids["radiologist_id"],
            "technologist_id": ids["technologist_id"],
            "scheduled_on_at": study.scheduled_on_at,
            "scheduled_for_at": study.scheduled_for_at,
            "performed_at": study.performed_at,
            "approved_at": study.approved_at,
            "last_report_version": study.report_version,
            "has_addendum": study.has_addendum,
            "addendum_count": study.addendum_count,
            "agenda_wait_minutes": study.agenda_wait_minutes,
            "report_turnaround_minutes": study.report_turnaround_minutes,
            "same_day_report": study.same_day_report,
            "within_sla": ids["within_sla"],
            "sla_minutes": ids["sla_minutes"],
            "procedure_weight": study.procedure_weight,
            "updated_from_source_at": now,
            "updated_at": now,
        }

    def upsert_batch(self, studies: list[TransformedStudy]) -> tuple[int, int]:
        if not studies:
            return 0, 0

        rows = [self._build_row(s) for s in studies]
        inserted = 0
        updated = 0

        for i in range(0, len(rows), self.settings.etl_batch_size):
            chunk = rows[i : i + self.settings.etl_batch_size]
            stmt = insert(FactImagingStudy).values(chunk)
            stmt = stmt.on_conflict_do_update(
                index_elements=[FactImagingStudy.source_site_worklist_key],
                set_={
                    "source_pps_key": stmt.excluded.source_pps_key,
                    "site_id": stmt.excluded.site_id,
                    "modality_id": stmt.excluded.modality_id,
                    "study_id": stmt.excluded.study_id,
                    "patient_class_id": stmt.excluded.patient_class_id,
                    "status_id": stmt.excluded.status_id,
                    "equipment_id": stmt.excluded.equipment_id,
                    "radiologist_id": stmt.excluded.radiologist_id,
                    "technologist_id": stmt.excluded.technologist_id,
                    "scheduled_on_at": stmt.excluded.scheduled_on_at,
                    "scheduled_for_at": stmt.excluded.scheduled_for_at,
                    "performed_at": stmt.excluded.performed_at,
                    "approved_at": stmt.excluded.approved_at,
                    "last_report_version": stmt.excluded.last_report_version,
                    "has_addendum": stmt.excluded.has_addendum,
                    "addendum_count": stmt.excluded.addendum_count,
                    "agenda_wait_minutes": stmt.excluded.agenda_wait_minutes,
                    "report_turnaround_minutes": stmt.excluded.report_turnaround_minutes,
                    "same_day_report": stmt.excluded.same_day_report,
                    "within_sla": stmt.excluded.within_sla,
                    "sla_minutes": stmt.excluded.sla_minutes,
                    "procedure_weight": stmt.excluded.procedure_weight,
                    "updated_from_source_at": stmt.excluded.updated_from_source_at,
                    "updated_at": stmt.excluded.updated_at,
                },
            )
            result = self.db.execute(stmt)
            # PostgreSQL no distingue insert/update en rowcount de ON CONFLICT fácilmente
            inserted += result.rowcount or 0

        self.db.flush()
        return inserted, updated
