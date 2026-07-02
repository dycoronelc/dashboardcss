from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.capacity import schemas
from app.capacity.filters import CapacityFilters
from app.core.active_staff import count_active_radiologists
from app.core.config import Settings, get_settings
from app.core.dimension_filters import (
    ACTIVE_EXECUTING_UNITS_SQL,
    executing_unit_exclusion,
)
from app.etl.capacity_constants import shifts_per_day_for


@dataclass
class _ResourceCounts:
    equipment: int
    technologist: int
    radiologist: int


@dataclass
class _NormRates:
    norm_code: str
    equipment_studies_per_hour: float
    physician_studies_per_hour: float
    technologist_studies_per_hour: float
    shift_hours: float
    capacity_factor: float


class CapacityService:
    SHIFT_HOURS = 8.0
    CAPACITY_FACTOR = 0.80

    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self.db = db
        self.settings = settings or get_settings()

    def get_filter_options(self) -> schemas.CapacityFilterOptionsResponse:
        units = self._options(ACTIVE_EXECUTING_UNITS_SQL)
        modalities = self._options(
            """
            SELECT modality_id AS id, modality_name AS label
            FROM analytics.dim_modality
            WHERE is_active AND modality_name <> 'Otros Estudios'
            ORDER BY modality_name
            """
        )
        shifts = [
            schemas.FilterOption(id="MORNING", label="Mañana (07:00–15:00)"),
            schemas.FilterOption(id="AFTERNOON", label="Tarde (15:00–23:00)"),
            schemas.FilterOption(id="NIGHT", label="Noche (23:00–07:00)"),
        ]
        bands = ["Óptima (91–100%)", "Aceptable (81–90%)", "Regular (71–80%)", "Baja (≤70%)"]
        return schemas.CapacityFilterOptionsResponse(
            executing_units=units,
            modalities=modalities,
            shifts=shifts,
            productivity_bands=bands,
        )

    def get_summary(
        self,
        filters: CapacityFilters,
        *,
        equipment_adjustment: int = 0,
        technologist_adjustment: int = 0,
        radiologist_adjustment: int = 0,
    ) -> schemas.CapacitySummaryResponse:
        production_rows = self._fetch_production(filters)
        ue_name = self._ue_name(filters.ue_id)
        active_radiologists = count_active_radiologists(
            self.db,
            month_from=filters.month_from,
            month_to=filters.month_to,
            ue_id=filters.ue_id,
        )

        # Recursos instalados (snapshot) = base del simulador y fórmulas de capacidad.
        base = self._resolve_resources(filters, production_rows)
        adj = _ResourceCounts(
            equipment=max(0, base.equipment + equipment_adjustment),
            technologist=max(0, base.technologist + technologist_adjustment),
            radiologist=max(0, base.radiologist + radiologist_adjustment),
        )
        scale_e = _scale(base.equipment, adj.equipment)
        scale_t = _scale(base.technologist, adj.technologist)
        scale_r = _scale(base.radiologist, adj.radiologist)

        if not production_rows:
            norms = self._default_norm()
            hours = norms.shift_hours * _working_days_in_range(
                filters.month_from, filters.month_to
            )
            factor = norms.capacity_factor
            cap_e = adj.equipment * hours * norms.equipment_studies_per_hour * factor
            cap_t = adj.technologist * hours * norms.technologist_studies_per_hour * factor
            cap_r = adj.radiologist * hours * norms.physician_studies_per_hour * factor
            installed = min(cap_e, cap_t, cap_r)
            return schemas.CapacitySummaryResponse(
                month_from=_format_month(filters.month_from),
                month_to=_format_month(filters.month_to),
                ue_id=filters.ue_id,
                ue_name=ue_name,
                shift_code=filters.shift_code,
                performed_studies=0,
                performed_points=Decimal("0"),
                capacity_studies_equipment=round(cap_e, 1),
                capacity_studies_technologist=round(cap_t, 1),
                capacity_studies_radiologist=round(cap_r, 1),
                capacity_studies_installed=round(installed, 1),
                utilization_pct=None,
                gap_studies=round(installed, 1),
                productivity_band=None,
                bottleneck=self._bottleneck(cap_e, cap_t, cap_r),
                active_equipment_count=adj.equipment,
                active_technologist_count=adj.technologist,
                active_radiologist_count=active_radiologists,
                capacity_factor=self.CAPACITY_FACTOR,
                shift_hours=self.SHIFT_HOURS,
                by_modality=[],
            )

        # Días hábiles por mes (cacheado) — la capacidad se calcula mes a mes.
        working_days_cache: dict[date, int] = {}

        def working_days(month: date) -> int:
            key = month.replace(day=1)
            if key not in working_days_cache:
                working_days_cache[key] = _working_days_in_month(key.year, key.month)
            return working_days_cache[key]

        modalities: dict[int, dict] = {}
        for row in production_rows:
            modality_id = int(row["modality_id"])
            entry = modalities.get(modality_id)
            if entry is None:
                norms = self._norm_for_modality(modality_id)
                entry = {
                    "modality_name": str(row["modality_name"]),
                    "norms": norms,
                    "performed": 0,
                    "points": Decimal("0"),
                    "cap_e": 0.0,
                    "cap_t": 0.0,
                    "cap_r": 0.0,
                }
                modalities[modality_id] = entry

            norms = entry["norms"]
            month = _as_month(row["metric_month"])
            shifts = shifts_per_day_for(str(row["norm_code"]), str(row["unit_type"]))
            hours = norms.shift_hours * working_days(month) * shifts
            factor = norms.capacity_factor

            equipment = float(row["equipment"] or 0) * scale_e
            technologist = float(row["technologist"] or 0) * scale_t
            radiologist = float(row["radiologist"] or 0) * scale_r

            entry["performed"] += int(row["performed_count"] or 0)
            entry["points"] += Decimal(str(row["points_sum"] or 0))
            entry["cap_e"] += equipment * hours * norms.equipment_studies_per_hour * factor
            entry["cap_t"] += technologist * hours * norms.technologist_studies_per_hour * factor
            entry["cap_r"] += radiologist * hours * norms.physician_studies_per_hour * factor

        by_modality: list[schemas.CapacityModalityRow] = []
        total_performed = 0
        total_points = Decimal("0")
        total_cap_equip = 0.0
        total_cap_tech = 0.0
        total_cap_rad = 0.0

        for modality_id, entry in modalities.items():
            cap_e = entry["cap_e"]
            cap_t = entry["cap_t"]
            cap_r = entry["cap_r"]
            installed = min(cap_e, cap_t, cap_r)
            performed = entry["performed"]
            utilization = round(performed * 100.0 / installed, 1) if installed > 0 else None

            by_modality.append(
                schemas.CapacityModalityRow(
                    modality_id=modality_id,
                    modality_name=entry["modality_name"],
                    norm_code=entry["norms"].norm_code,
                    performed_studies=performed,
                    performed_points=entry["points"],
                    capacity_studies_equipment=round(cap_e, 1),
                    capacity_studies_technologist=round(cap_t, 1),
                    capacity_studies_radiologist=round(cap_r, 1),
                    capacity_studies_installed=round(installed, 1),
                    utilization_pct=utilization,
                    bottleneck=self._bottleneck(cap_e, cap_t, cap_r),
                )
            )
            total_performed += performed
            total_points += entry["points"]
            total_cap_equip += cap_e
            total_cap_tech += cap_t
            total_cap_rad += cap_r

        by_modality.sort(key=lambda r: r.performed_studies, reverse=True)

        total_installed = min(total_cap_equip, total_cap_tech, total_cap_rad)
        utilization_total = (
            round(total_performed * 100.0 / total_installed, 1) if total_installed > 0 else None
        )

        return schemas.CapacitySummaryResponse(
            month_from=_format_month(filters.month_from),
            month_to=_format_month(filters.month_to),
            ue_id=filters.ue_id,
            ue_name=ue_name,
            shift_code=filters.shift_code,
            performed_studies=total_performed,
            performed_points=total_points.quantize(Decimal("0.01")),
            capacity_studies_equipment=round(total_cap_equip, 1),
            capacity_studies_technologist=round(total_cap_tech, 1),
            capacity_studies_radiologist=round(total_cap_rad, 1),
            capacity_studies_installed=round(total_installed, 1),
            utilization_pct=utilization_total,
            gap_studies=round(max(total_installed - total_performed, 0), 1),
            productivity_band=self._productivity_band(utilization_total),
            bottleneck=self._bottleneck(total_cap_equip, total_cap_tech, total_cap_rad),
            active_equipment_count=adj.equipment,
            active_technologist_count=adj.technologist,
            active_radiologist_count=active_radiologists,
            capacity_factor=self.CAPACITY_FACTOR,
            shift_hours=self.SHIFT_HOURS,
            by_modality=by_modality,
        )

    def simulate_scenario(
        self,
        filters: CapacityFilters,
        request: schemas.CapacityScenarioRequest,
    ) -> schemas.CapacityScenarioResponse:
        baseline = self.get_summary(filters)
        scenario = self.get_summary(
            filters,
            equipment_adjustment=request.equipment_adjustment,
            technologist_adjustment=request.technologist_adjustment,
            radiologist_adjustment=request.radiologist_adjustment,
        )
        return schemas.CapacityScenarioResponse(
            baseline=baseline,
            scenario=scenario,
            equipment_adjustment=request.equipment_adjustment,
            technologist_adjustment=request.technologist_adjustment,
            radiologist_adjustment=request.radiologist_adjustment,
        )

    def _fetch_production(self, filters: CapacityFilters) -> list[dict]:
        """Producción por modalidad, mes y tipo de unidad con recursos de red.

        La subconsulta agrega primero por UE+mes (MAX de recursos entre turnos =
        equipos/personas distintas sin duplicar) y luego SUMA por la red, de modo
        que cada modalidad usa sus propios recursos y no el total de toda la red.
        Se conserva ``unit_type`` para aplicar jornadas por tipo de unidad
        (alta complejidad opera turno extendido en hospitales).
        """
        where, params = filters.where_clauses("asp")
        sql = f"""
        SELECT
          modality_id,
          modality_name,
          norm_code,
          metric_month,
          unit_type,
          SUM(performed_count) AS performed_count,
          SUM(points_sum) AS points_sum,
          SUM(equipment) AS equipment,
          SUM(technologist) AS technologist,
          SUM(radiologist) AS radiologist
        FROM (
          SELECT
            asp.modality_id,
            dm.modality_name,
            COALESCE(dnm.norm_code, 'GENERICO') AS norm_code,
            asp.metric_month,
            du.unit_type,
            asp.ue_id,
            SUM(asp.performed_count) AS performed_count,
            SUM(asp.points_sum) AS points_sum,
            MAX(asp.active_equipment_count) AS equipment,
            MAX(asp.active_technologist_count) AS technologist,
            MAX(asp.active_radiologist_count) AS radiologist
          FROM analytics.agg_shift_production asp
          INNER JOIN analytics.dim_modality dm ON dm.modality_id = asp.modality_id
          INNER JOIN analytics.dim_executing_unit du ON du.ue_id = asp.ue_id
          LEFT JOIN analytics.dim_modality_norm_map map ON map.modality_id = asp.modality_id
          LEFT JOIN analytics.dim_norm_modality dnm ON dnm.norm_modality_id = map.norm_modality_id
          WHERE dm.modality_name <> 'Otros Estudios'
            AND {executing_unit_exclusion("du")}
          {where}
          GROUP BY asp.modality_id, dm.modality_name, COALESCE(dnm.norm_code, 'GENERICO'),
                   asp.metric_month, du.unit_type, asp.ue_id
        ) per_ue
        GROUP BY modality_id, modality_name, norm_code, metric_month, unit_type
        ORDER BY performed_count DESC
        """
        return [dict(r) for r in self.db.execute(text(sql), params).mappings()]

    def _resolve_resources(
        self,
        filters: CapacityFilters,
        production_rows: list[dict],
    ) -> _ResourceCounts:
        snapshot = self._monthly_snapshot(filters.ue_id, filters.month_to)
        if snapshot and (snapshot.equipment or snapshot.technologist or snapshot.radiologist):
            return snapshot

        if production_rows:
            # Sin snapshot: aproximar recursos de red sumando por mes (equipos de
            # distintas modalidades son distintos) y tomando el mes más alto.
            per_month: dict[date, _ResourceCounts] = {}
            for r in production_rows:
                key = _as_month(r["metric_month"])
                acc = per_month.get(key, _ResourceCounts(0, 0, 0))
                per_month[key] = _ResourceCounts(
                    equipment=acc.equipment + int(r.get("equipment") or 0),
                    technologist=acc.technologist + int(r.get("technologist") or 0),
                    radiologist=acc.radiologist + int(r.get("radiologist") or 0),
                )
            return _ResourceCounts(
                equipment=max((c.equipment for c in per_month.values()), default=0),
                technologist=max((c.technologist for c in per_month.values()), default=0),
                radiologist=max((c.radiologist for c in per_month.values()), default=0),
            )
        return _ResourceCounts(equipment=0, technologist=0, radiologist=0)

    def _monthly_snapshot(self, ue_id: int | None, ref: date) -> _ResourceCounts | None:
        month_start = ref.replace(day=1)
        params: dict = {"snapshot_month": month_start}
        ue_clause = ""
        if ue_id is not None:
            ue_clause = "AND ue_id = :ue_id"
            params["ue_id"] = ue_id

        sql = f"""
        SELECT
          COALESCE(SUM(active_equipment_count), 0) AS equipment,
          COALESCE(SUM(active_technologist_count), 0) AS technologist,
          COALESCE(SUM(active_radiologist_count), 0) AS radiologist
        FROM analytics.fact_capacity_monthly_snapshot
        WHERE snapshot_month = :snapshot_month
        {ue_clause}
        """
        row = self.db.execute(text(sql), params).mappings().first()
        if not row:
            return None
        return _ResourceCounts(
            equipment=int(row["equipment"] or 0),
            technologist=int(row["technologist"] or 0),
            radiologist=int(row["radiologist"] or 0),
        )

    def _norm_for_modality(self, modality_id: int) -> _NormRates:
        sql = """
        SELECT
          COALESCE(dnm.norm_code, 'GENERICO') AS norm_code,
          COALESCE(dnm.equipment_studies_per_hour, gen.equipment_studies_per_hour) AS equipment_studies_per_hour,
          COALESCE(dnm.physician_studies_per_hour, gen.physician_studies_per_hour) AS physician_studies_per_hour,
          COALESCE(dnm.technologist_studies_per_hour, gen.technologist_studies_per_hour) AS technologist_studies_per_hour,
          COALESCE(dnm.shift_hours, gen.shift_hours) AS shift_hours,
          COALESCE(dnm.capacity_factor, gen.capacity_factor) AS capacity_factor
        FROM analytics.dim_modality dm
        LEFT JOIN analytics.dim_modality_norm_map map ON map.modality_id = dm.modality_id
        LEFT JOIN analytics.dim_norm_modality dnm ON dnm.norm_modality_id = map.norm_modality_id
        CROSS JOIN analytics.dim_norm_modality gen
        WHERE dm.modality_id = :modality_id
          AND gen.norm_code = 'GENERICO'
        LIMIT 1
        """
        row = self.db.execute(text(sql), {"modality_id": modality_id}).mappings().first()
        if not row:
            return self._default_norm()
        return _NormRates(
            norm_code=str(row["norm_code"]),
            equipment_studies_per_hour=float(row["equipment_studies_per_hour"]),
            physician_studies_per_hour=float(row["physician_studies_per_hour"]),
            technologist_studies_per_hour=float(row["technologist_studies_per_hour"]),
            shift_hours=float(row["shift_hours"]),
            capacity_factor=float(row["capacity_factor"]),
        )

    def _default_norm(self) -> _NormRates:
        return _NormRates(
            norm_code="GENERICO",
            equipment_studies_per_hour=3.0,
            physician_studies_per_hour=3.0,
            technologist_studies_per_hour=3.0,
            shift_hours=self.SHIFT_HOURS,
            capacity_factor=self.CAPACITY_FACTOR,
        )

    @staticmethod
    def _bottleneck(cap_e: float, cap_t: float, cap_r: float) -> str:
        caps = {"EQUIPMENT": cap_e, "TECHNOLOGIST": cap_t, "RADIOLOGIST": cap_r}
        return min(caps, key=caps.get)

    @staticmethod
    def _productivity_band(utilization: float | None) -> str | None:
        if utilization is None:
            return None
        if utilization >= 91:
            return "Óptima"
        if utilization >= 81:
            return "Aceptable"
        if utilization >= 71:
            return "Regular"
        return "Baja"

    def _ue_name(self, ue_id: int | None) -> str | None:
        if ue_id is None:
            return None
        return self.db.execute(
            text("SELECT ue_name FROM analytics.dim_executing_unit WHERE ue_id = :id"),
            {"id": ue_id},
        ).scalar_one_or_none()

    def _options(self, sql: str) -> list[schemas.FilterOption]:
        rows = self.db.execute(text(sql)).mappings().all()
        return [schemas.FilterOption(id=row["id"], label=row["label"]) for row in rows]


def _next_month(month_start: date) -> date:
    if month_start.month == 12:
        return month_start.replace(year=month_start.year + 1, month=1)
    return month_start.replace(month=month_start.month + 1)


def _working_days_in_month(year: int, month: int) -> int:
    """Días hábiles (lunes a viernes) del mes."""
    return sum(
        1
        for _day, weekday in calendar.Calendar().itermonthdays2(year, month)
        if _day != 0 and weekday < 5
    )


def _working_days_in_range(month_from: date, month_to: date) -> int:
    total = 0
    cursor = month_from.replace(day=1)
    end = month_to.replace(day=1)
    while cursor <= end:
        total += _working_days_in_month(cursor.year, cursor.month)
        cursor = _next_month(cursor)
    return total


def _scale(base: int, adjusted: int) -> float:
    """Factor proporcional para el simulador (mantiene la distribución por modalidad)."""
    if base <= 0:
        return 1.0
    return adjusted / base


def _as_month(value: object) -> date:
    if isinstance(value, date):
        return value.replace(day=1)
    parsed = date.fromisoformat(str(value)[:10])
    return parsed.replace(day=1)


def _format_month(month_start: date) -> str:
    return month_start.strftime("%Y-%m")
