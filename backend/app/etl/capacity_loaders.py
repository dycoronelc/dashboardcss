from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.etl.capacity_constants import (
    NORM_MODALITY_SEEDS,
    infer_unit_type,
    map_ris_modality_to_norm,
    shifts_for_unit_type,
)
from app.etl.capacity_transformers import normalize_shift_label
from app.models.analytics import (
    AggShiftProduction,
    DimExecutingUnit,
    DimModality,
    DimModalityNormMap,
    DimNormModality,
    FactCapacityMonthlySnapshot,
)


class CapacityLoader:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._ue_by_org_key: dict[int, int] = {}
        self._norm_by_code: dict[str, int] = {}
        self._modality_by_code: dict[str, int] = {}
        self._mapped_modality_ids: set[int] = set()
        self._load_caches()

    def _load_caches(self) -> None:
        for ue in self.db.scalars(select(DimExecutingUnit)).all():
            self._ue_by_org_key[ue.source_org_key] = ue.ue_id
        for norm in self.db.scalars(select(DimNormModality)).all():
            self._norm_by_code[norm.norm_code] = norm.norm_modality_id
        for mod in self.db.scalars(select(DimModality)).all():
            self._modality_by_code[mod.modality_code] = mod.modality_id
        for map_row in self.db.scalars(select(DimModalityNormMap.modality_id)).all():
            self._mapped_modality_ids.add(map_row)

    def ensure_norm_catalog(self) -> int:
        """Idempotente: inserta modalidades normativas si faltan."""
        inserted = 0
        for seed in NORM_MODALITY_SEEDS:
            if seed.norm_code in self._norm_by_code:
                continue
            row = DimNormModality(
                norm_code=seed.norm_code,
                norm_name=seed.norm_name,
                equipment_studies_per_hour=Decimal(str(seed.equipment_studies_per_hour)),
                physician_studies_per_hour=Decimal(str(seed.physician_studies_per_hour)),
                technologist_studies_per_hour=Decimal(str(seed.technologist_studies_per_hour)),
                physician_points_per_hour=Decimal(str(seed.physician_points_per_hour)),
                technologist_points_per_hour=Decimal(str(seed.technologist_points_per_hour)),
            )
            self.db.add(row)
            self.db.flush()
            self._norm_by_code[seed.norm_code] = row.norm_modality_id
            inserted += 1
        return inserted

    def upsert_executing_units(self, rows: list[dict]) -> tuple[int, int]:
        upserted = 0
        for raw in rows:
            source_key = int(raw["cod_ejecutora"])
            name = str(raw["u_ejecutora"]).strip()[:180]
            unit_type = infer_unit_type(name, source_key)
            shifts = shifts_for_unit_type(unit_type)
            ue_code = f"UE_{source_key}"

            existing = self.db.scalar(
                select(DimExecutingUnit).where(DimExecutingUnit.source_org_key == source_key)
            )
            if existing:
                existing.ue_name = name
                existing.ue_code = ue_code
                existing.unit_type = unit_type
                existing.shifts_enabled = shifts
                existing.province = _opt_str(raw.get("province"), 80)
                existing.city = _opt_str(raw.get("city"), 80)
                existing.is_active = True
                self._ue_by_org_key[source_key] = existing.ue_id
            else:
                row = DimExecutingUnit(
                    source_org_key=source_key,
                    ue_code=ue_code,
                    ue_name=name,
                    unit_type=unit_type,
                    shifts_enabled=shifts,
                    province=_opt_str(raw.get("province"), 80),
                    city=_opt_str(raw.get("city"), 80),
                )
                self.db.add(row)
                self.db.flush()
                self._ue_by_org_key[source_key] = row.ue_id
            upserted += 1
        return upserted, 0

    def upsert_monthly_snapshot(
        self,
        snapshot_month: date,
        rows: list[dict],
    ) -> int:
        loaded = 0
        month_start = snapshot_month.replace(day=1)
        for raw in rows:
            ue_id = self._resolve_ue_id(raw)
            if ue_id is None:
                continue
            payload = {
                "snapshot_month": month_start,
                "ue_id": ue_id,
                "active_equipment_count": int(raw.get("active_equipment_count") or 0),
                "active_technologist_count": int(raw.get("active_technologist_count") or 0),
                "active_radiologist_count": int(raw.get("active_radiologist_count") or 0),
                "loaded_at": datetime.now(UTC),
            }
            stmt = insert(FactCapacityMonthlySnapshot).values(payload)
            stmt = stmt.on_conflict_do_update(
                index_elements=[
                    FactCapacityMonthlySnapshot.snapshot_month,
                    FactCapacityMonthlySnapshot.ue_id,
                ],
                set_={
                    "active_equipment_count": stmt.excluded.active_equipment_count,
                    "active_technologist_count": stmt.excluded.active_technologist_count,
                    "active_radiologist_count": stmt.excluded.active_radiologist_count,
                    "loaded_at": stmt.excluded.loaded_at,
                },
            )
            self.db.execute(stmt)
            loaded += 1
        return loaded

    def rebuild_shift_production(
        self,
        start_month: date,
        end_month: date,
        rows: list[dict],
    ) -> int:
        self.db.execute(
            delete(AggShiftProduction).where(
                AggShiftProduction.metric_month >= start_month,
                AggShiftProduction.metric_month <= end_month,
            )
        )

        aggregated = self._aggregate_shift_rows(rows)
        inserted = 0
        for payload in aggregated.values():
            self.db.add(AggShiftProduction(**payload))
            inserted += 1

        self.db.flush()
        return inserted

    def _aggregate_shift_rows(self, rows: list[dict]) -> dict[tuple, dict]:
        """Fusiona filas Oracle con la misma clave mensual (p. ej. modalidad ambigua)."""
        aggregated: dict[tuple, dict] = {}
        for raw in rows:
            ue_id = self._resolve_ue_id(raw)
            if ue_id is None:
                continue

            metric_month = _to_date(raw.get("metric_month"))
            if metric_month is None:
                continue
            metric_month = metric_month.replace(day=1)

            modality_code = str(raw.get("modality_code") or "UNKNOWN").strip().upper()[:20]
            modality_name = str(raw.get("modality_name") or modality_code).strip()[:120]
            modality_id = self._get_or_create_modality(modality_code, modality_name)

            norm_code = map_ris_modality_to_norm(modality_name, modality_code)
            norm_modality_id = self._norm_by_code.get(norm_code)
            self._ensure_modality_norm_map(modality_id, norm_modality_id, norm_code)

            shift_code = normalize_shift_label(raw.get("shift_label"))
            key = (metric_month, ue_id, shift_code, modality_id)

            performed = int(raw.get("performed_count") or 0)
            reported = int(raw.get("reported_count") or 0)
            points = Decimal(str(raw.get("points_sum") or 0))
            equip = int(raw.get("active_equipment_count") or 0)
            tech = int(raw.get("active_technologist_count") or 0)
            rad = int(raw.get("active_radiologist_count") or 0)

            if key not in aggregated:
                aggregated[key] = {
                    "metric_month": metric_month,
                    "ue_id": ue_id,
                    "shift_code": shift_code,
                    "modality_id": modality_id,
                    "norm_modality_id": norm_modality_id,
                    "performed_count": performed,
                    "reported_count": reported,
                    "points_sum": points,
                    "active_equipment_count": equip,
                    "active_technologist_count": tech,
                    "active_radiologist_count": rad,
                }
            else:
                bucket = aggregated[key]
                bucket["performed_count"] += performed
                bucket["reported_count"] += reported
                bucket["points_sum"] += points
                bucket["active_equipment_count"] = max(bucket["active_equipment_count"], equip)
                bucket["active_technologist_count"] = max(bucket["active_technologist_count"], tech)
                bucket["active_radiologist_count"] = max(bucket["active_radiologist_count"], rad)

        return aggregated

    def _resolve_ue_id(self, raw: dict) -> int | None:
        key = raw.get("cod_ejecutora")
        if key is None:
            return None
        source_key = int(key)
        if source_key in self._ue_by_org_key:
            return self._ue_by_org_key[source_key]
        ue = self.db.scalar(
            select(DimExecutingUnit).where(DimExecutingUnit.source_org_key == source_key)
        )
        if ue:
            self._ue_by_org_key[source_key] = ue.ue_id
            return ue.ue_id
        return None

    def _get_or_create_modality(self, code: str, name: str) -> int:
        if code in self._modality_by_code:
            return self._modality_by_code[code]
        row = DimModality(modality_code=code, modality_name=name)
        self.db.add(row)
        self.db.flush()
        self._modality_by_code[code] = row.modality_id
        return row.modality_id

    def _ensure_modality_norm_map(
        self,
        modality_id: int,
        norm_modality_id: int | None,
        norm_code: str,
    ) -> None:
        if norm_modality_id is None or modality_id in self._mapped_modality_ids:
            return
        existing = self.db.scalar(
            select(DimModalityNormMap).where(DimModalityNormMap.modality_id == modality_id)
        )
        if existing:
            self._mapped_modality_ids.add(modality_id)
            if existing.norm_modality_id != norm_modality_id:
                existing.norm_modality_id = norm_modality_id
                existing.match_rule = f"auto:{norm_code}"
            return
        self.db.add(
            DimModalityNormMap(
                modality_id=modality_id,
                norm_modality_id=norm_modality_id,
                match_rule=f"auto:{norm_code}",
            )
        )
        self._mapped_modality_ids.add(modality_id)


def _opt_str(value: object | None, max_len: int) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text[:max_len] if text else None


def _to_date(value: object | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    return None
