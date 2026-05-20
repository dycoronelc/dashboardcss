from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.etl.transformers import TransformedStudy, hash_person_key
from app.models.analytics import (
    DimEquipment,
    DimModality,
    DimPatientClass,
    DimSite,
    DimStaff,
    DimStatus,
    DimStudy,
    SlaRule,
)


class DimensionRegistry:
    """Resuelve y crea dimensiones en PostgreSQL durante el ETL."""

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()
        self._sites: dict[str, int] = {}
        self._modalities: dict[str, int] = {}
        self._patient_classes: dict[str, int] = {}
        self._statuses: dict[int, int] = {}
        self._studies: dict[str, int] = {}
        self._equipment: dict[str, int] = {}
        self._staff: dict[str, int] = {}
        self._staff_alias_counters: dict[str, int] = {"RADIOLOGIST": 0, "TECHNOLOGIST": 0}
        self._sla_cache: dict[tuple[int | None, int | None], int] = {}
        self._load_existing()

    def _load_existing(self) -> None:
        for site in self.db.scalars(select(DimSite)).all():
            self._sites[site.site_code] = site.site_id
        for mod in self.db.scalars(select(DimModality)).all():
            self._modalities[mod.modality_code] = mod.modality_id
        for pc in self.db.scalars(select(DimPatientClass)).all():
            if pc.source_key:
                self._patient_classes[pc.source_key] = pc.patient_class_id
        for st in self.db.scalars(select(DimStatus)).all():
            self._statuses[st.source_status_key] = st.status_id
        for study in self.db.scalars(select(DimStudy)).all():
            if study.source_rp_code_key:
                self._studies[study.source_rp_code_key] = study.study_id
        for eq in self.db.scalars(select(DimEquipment)).all():
            if eq.source_modality_key:
                self._equipment[eq.source_modality_key] = eq.equipment_id
        for staff in self.db.scalars(select(DimStaff)).all():
            self._staff[staff.source_person_key_hash] = staff.staff_id

    def get_site_id(self, site_code: str) -> int:
        if site_code in self._sites:
            return self._sites[site_code]
        site = self.db.scalar(select(DimSite).where(DimSite.site_code == site_code))
        if site:
            self._sites[site_code] = site.site_id
            return site.site_id
        raise KeyError(f"Sede no configurada: {site_code}")

    def get_modality_id(self, code: str, name: str) -> int:
        code = code or "UNKNOWN"
        if code in self._modalities:
            return self._modalities[code]
        row = DimModality(modality_code=code, modality_name=name[:120])
        self.db.add(row)
        self.db.flush()
        self._modalities[code] = row.modality_id
        return row.modality_id

    def get_patient_class_id(self, source_key: str | None, name: str) -> int | None:
        key = source_key or f"name:{name}"
        if key in self._patient_classes:
            return self._patient_classes[key]
        row = DimPatientClass(source_key=source_key, patient_class_name=name[:120])
        self.db.add(row)
        self.db.flush()
        self._patient_classes[key] = row.patient_class_id
        return row.patient_class_id

    def get_status_id(self, source_key: int, name: str, group: str) -> int:
        if source_key in self._statuses:
            return self._statuses[source_key]
        row = DimStatus(
            source_status_key=source_key,
            status_name=name[:120],
            status_group=group[:60],
        )
        self.db.add(row)
        self.db.flush()
        self._statuses[source_key] = row.status_id
        return row.status_id

    def get_study_id(self, source_key: str | None, name: str, modality_id: int | None) -> int | None:
        if not source_key:
            return None
        if source_key in self._studies:
            return self._studies[source_key]
        row = DimStudy(
            source_rp_code_key=source_key,
            study_name=name[:250],
            modality_id=modality_id,
        )
        self.db.add(row)
        self.db.flush()
        self._studies[source_key] = row.study_id
        return row.study_id

    def get_equipment_id(
        self,
        source_key: str | None,
        code: str | None,
        name: str | None,
        site_id: int,
        modality_id: int | None,
    ) -> int | None:
        if not source_key:
            return None
        if source_key in self._equipment:
            return self._equipment[source_key]
        row = DimEquipment(
            source_modality_key=source_key,
            equipment_code=code,
            equipment_name=name,
            site_id=site_id,
            modality_id=modality_id,
        )
        self.db.add(row)
        self.db.flush()
        self._equipment[source_key] = row.equipment_id
        return row.equipment_id

    def get_staff_id(
        self,
        person_key: str | None,
        display_name: str | None,
        staff_type: str,
    ) -> int | None:
        if not person_key:
            return None
        person_hash = hash_person_key(person_key, self.settings.staff_hash_salt)
        if person_hash in self._staff:
            return self._staff[person_hash]

        if self.settings.anonymize_staff:
            self._staff_alias_counters[staff_type] = self._staff_alias_counters.get(staff_type, 0) + 1
            n = self._staff_alias_counters[staff_type]
            label = "Radiólogo" if staff_type == "RADIOLOGIST" else "Técnico"
            final_name = f"{label} {n:03d}"
        else:
            final_name = (display_name or f"{staff_type}-{person_key[-6:]}")[:160]

        row = DimStaff(
            source_person_key_hash=person_hash,
            staff_code=person_key[-6:] if len(person_key) >= 6 else person_key,
            display_name=final_name,
            staff_type=staff_type,
        )
        self.db.add(row)
        self.db.flush()
        self._staff[person_hash] = row.staff_id
        return row.staff_id

    def resolve_sla_minutes(
        self,
        modality_id: int | None,
        patient_class_id: int | None,
    ) -> int | None:
        cache_key = (modality_id, patient_class_id)
        if cache_key in self._sla_cache:
            return self._sla_cache[cache_key]

        rule = self.db.scalar(
            select(SlaRule)
            .where(
                SlaRule.is_active.is_(True),
                SlaRule.modality_id == modality_id,
                SlaRule.patient_class_id == patient_class_id,
            )
            .limit(1)
        )
        if rule is None and patient_class_id is not None:
            rule = self.db.scalar(
                select(SlaRule)
                .where(
                    SlaRule.is_active.is_(True),
                    SlaRule.modality_id == modality_id,
                    SlaRule.patient_class_id.is_(None),
                )
                .limit(1)
            )
        if rule is None:
            rule = self.db.scalar(
                select(SlaRule)
                .where(
                    SlaRule.is_active.is_(True),
                    SlaRule.modality_id.is_(None),
                    SlaRule.patient_class_id.is_(None),
                )
                .limit(1)
            )

        minutes = rule.sla_minutes if rule else None
        self._sla_cache[cache_key] = minutes
        return minutes

    def resolve_fact_ids(self, study: TransformedStudy) -> dict:
        site_id = self.get_site_id(study.site_code)
        modality_id = self.get_modality_id(study.modality_code, study.modality_name)
        patient_class_id = self.get_patient_class_id(
            study.source_patient_class_key,
            study.patient_class_name,
        )
        status_id = self.get_status_id(
            study.source_status_key,
            study.status_name,
            study.status_group,
        )
        study_id = self.get_study_id(study.source_rp_code_key, study.study_name, modality_id)
        equipment_id = self.get_equipment_id(
            study.source_modality_key,
            study.equipment_code,
            study.equipment_name,
            site_id,
            modality_id,
        )
        radiologist_id = self.get_staff_id(
            study.radiologist_person_key,
            study.radiologist_display_name,
            "RADIOLOGIST",
        )
        technologist_id = self.get_staff_id(
            study.technologist_person_key,
            study.technologist_display_name,
            "TECHNOLOGIST",
        )
        sla_minutes = self.resolve_sla_minutes(modality_id, patient_class_id)

        within_sla = None
        if study.report_turnaround_minutes is not None and sla_minutes is not None:
            within_sla = study.report_turnaround_minutes <= sla_minutes

        return {
            "site_id": site_id,
            "modality_id": modality_id,
            "patient_class_id": patient_class_id,
            "status_id": status_id,
            "study_id": study_id,
            "equipment_id": equipment_id,
            "radiologist_id": radiologist_id,
            "technologist_id": technologist_id,
            "sla_minutes": sla_minutes,
            "within_sla": within_sla,
        }
