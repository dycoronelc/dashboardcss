from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.privacy import hash_person_key
from app.etl.capacity_loaders import CapacityLoader
from app.models.analytics import (
    AggLunitBand,
    AggLunitChest,
    AggLunitMammography,
    AggMammographyBirads,
    AggMammographyTiming,
    AggRadiologistPointsMonthly,
    AggRfmProcedure,
    AggRfmRadiologist,
    DimExecutingUnit,
)


def _as_date(value) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    return date.fromisoformat(str(value)[:10])


class InformeLoader:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self._capacity = CapacityLoader(db)
        self._ue_by_org_key: dict[int, int] = {}
        self._refresh_ue_cache()

    def _refresh_ue_cache(self) -> None:
        self._ue_by_org_key = {
            ue.source_org_key: ue.ue_id
            for ue in self.db.scalars(select(DimExecutingUnit)).all()
        }

    def ensure_ue_catalog(self, rows: list[dict]) -> None:
        ue_rows = [
            {
                "cod_ejecutora": r.get("cod_ejecutora"),
                "u_ejecutora": r.get("u_ejecutora"),
            }
            for r in rows
            if r.get("cod_ejecutora") is not None
        ]
        if ue_rows:
            self._capacity.upsert_executing_units(ue_rows)
            self._refresh_ue_cache()

    def _ue_id(self, cod) -> int | None:
        if cod is None:
            return None
        return self._ue_by_org_key.get(int(cod))

    def rebuild_points_monthly(
        self, start_month: date, end_month: date, rows: list[dict]
    ) -> int:
        self.ensure_ue_catalog(rows)
        self.db.execute(
            delete(AggRadiologistPointsMonthly).where(
                AggRadiologistPointsMonthly.metric_month >= start_month,
                AggRadiologistPointsMonthly.metric_month <= end_month,
            )
        )
        count = 0
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            person_key = str(raw.get("person_key") or raw.get("rad_code") or "unknown")
            rad_key = hash_person_key(person_key, self.settings.staff_hash_salt)
            label = str(raw.get("radiologist_name") or raw.get("rad_code") or "Radiólogo")[:120]
            stmt = insert(AggRadiologistPointsMonthly).values(
                metric_month=_as_date(raw["metric_month"]),
                ue_id=ue_id,
                radiologist_key=rad_key,
                radiologist_label=label,
                study_count=int(raw.get("study_count") or 0),
                points_sum=Decimal(str(raw.get("points_sum") or 0)),
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=["metric_month", "ue_id", "radiologist_key"],
                set_={
                    "radiologist_label": label,
                    "study_count": int(raw.get("study_count") or 0),
                    "points_sum": Decimal(str(raw.get("points_sum") or 0)),
                },
            )
            self.db.execute(stmt)
            count += 1
        return count

    def rebuild_mammography_timing(
        self, start_month: date, end_month: date, rows: list[dict]
    ) -> int:
        self.ensure_ue_catalog(rows)
        self.db.execute(
            delete(AggMammographyTiming).where(
                AggMammographyTiming.metric_month >= start_month,
                AggMammographyTiming.metric_month <= end_month,
            )
        )
        count = 0
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            timing_type = str(raw.get("timing_type") or "Informe")
            avg_days = raw.get("avg_days")
            metric_value = (
                Decimal(str(avg_days))
                if avg_days is not None
                else Decimal(str(raw.get("sample_count") or 0))
            )
            stmt = insert(AggMammographyTiming).values(
                metric_month=_as_date(raw["metric_month"]),
                ue_id=ue_id,
                timing_type=timing_type,
                avg_days=Decimal(str(avg_days)) if avg_days is not None else None,
                metric_value=metric_value,
                sample_count=int(raw.get("sample_count") or 0),
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=["metric_month", "ue_id", "timing_type"],
                set_={
                    "avg_days": Decimal(str(avg_days)) if avg_days is not None else None,
                    "metric_value": metric_value,
                    "sample_count": int(raw.get("sample_count") or 0),
                },
            )
            self.db.execute(stmt)
            count += 1
        return count

    def rebuild_rfm(self, metric_month: date, rows: list[dict]) -> int:
        self.ensure_ue_catalog(rows)
        metric_month = metric_month.replace(day=1)
        self.db.execute(
            delete(AggRfmProcedure).where(AggRfmProcedure.metric_month == metric_month)
        )
        count = 0
        for payload in self._aggregate_rfm_rows(metric_month, rows).values():
            self.db.execute(insert(AggRfmProcedure).values(**payload))
            count += 1
        return count

    def _aggregate_rfm_rows(self, metric_month: date, rows: list[dict]) -> dict[tuple, dict]:
        """Fusiona procedimientos duplicados (mismo código truncado o variante Oracle)."""
        aggregated: dict[tuple, dict] = {}
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            procedure_code = str(raw.get("procedure_code") or "")[:40]
            key = (metric_month, ue_id, procedure_code)

            order_count = int(raw.get("order_count") or 0)
            points_sum = Decimal(str(raw.get("points_sum") or 0))
            combined_score = Decimal(str(raw.get("combined_score") or 0))
            last_order = (
                _as_date(raw["last_order_date"]) if raw.get("last_order_date") else None
            )

            if key not in aggregated:
                aggregated[key] = {
                    "metric_month": metric_month,
                    "ue_id": ue_id,
                    "procedure_code": procedure_code,
                    "procedure_name": str(raw.get("procedure_name") or "")[:200],
                    "last_order_date": last_order,
                    "order_count": order_count,
                    "points_sum": points_sum,
                    "r_score": int(raw.get("r_score") or 0),
                    "f_score": int(raw.get("f_score") or 0),
                    "m_score": int(raw.get("m_score") or 0),
                    "combined_score": combined_score,
                    "rfm_code": str(raw.get("rfm_code") or "000"),
                }
                continue

            bucket = aggregated[key]
            bucket["order_count"] += order_count
            bucket["points_sum"] += points_sum
            if last_order and (
                bucket["last_order_date"] is None or last_order > bucket["last_order_date"]
            ):
                bucket["last_order_date"] = last_order
            if combined_score >= bucket["combined_score"]:
                bucket["procedure_name"] = str(raw.get("procedure_name") or bucket["procedure_name"])[
                    :200
                ]
                bucket["r_score"] = int(raw.get("r_score") or 0)
                bucket["f_score"] = int(raw.get("f_score") or 0)
                bucket["m_score"] = int(raw.get("m_score") or 0)
                bucket["combined_score"] = combined_score
                bucket["rfm_code"] = str(raw.get("rfm_code") or "000")

        return aggregated

    def rebuild_rfm_radiologists(self, metric_month: date, rows: list[dict]) -> int:
        self.ensure_ue_catalog(rows)
        metric_month = metric_month.replace(day=1)
        self.db.execute(
            delete(AggRfmRadiologist).where(AggRfmRadiologist.metric_month == metric_month)
        )
        count = 0
        for payload in self._aggregate_rfm_radiologist_rows(metric_month, rows).values():
            self.db.execute(insert(AggRfmRadiologist).values(**payload))
            count += 1
        return count

    def _aggregate_rfm_radiologist_rows(
        self, metric_month: date, rows: list[dict]
    ) -> dict[tuple, dict]:
        aggregated: dict[tuple, dict] = {}
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            person_key = str(raw.get("person_key") or raw.get("rad_code") or "unknown")
            rad_key = hash_person_key(person_key, self.settings.staff_hash_salt)
            label = str(raw.get("radiologist_name") or raw.get("rad_code") or "Radiólogo")[:120]
            key = (metric_month, ue_id, rad_key)

            study_count = int(raw.get("study_count") or 0)
            points_sum = Decimal(str(raw.get("points_sum") or 0))
            last_report = (
                _as_date(raw["last_report_date"]) if raw.get("last_report_date") else None
            )

            if key not in aggregated:
                aggregated[key] = {
                    "metric_month": metric_month,
                    "ue_id": ue_id,
                    "radiologist_key": rad_key,
                    "radiologist_label": label,
                    "last_report_date": last_report,
                    "study_count": study_count,
                    "points_sum": points_sum,
                }
                continue

            bucket = aggregated[key]
            bucket["study_count"] += study_count
            bucket["points_sum"] += points_sum
            if last_report and (
                bucket["last_report_date"] is None or last_report > bucket["last_report_date"]
            ):
                bucket["last_report_date"] = last_report
            if len(label) > len(bucket["radiologist_label"]):
                bucket["radiologist_label"] = label

        return aggregated

    def rebuild_lunit_bands(
        self,
        program: str,
        start_month: date,
        end_month: date,
        rows: list[dict],
    ) -> int:
        self.ensure_ue_catalog(rows)
        self.db.execute(
            delete(AggLunitBand).where(
                AggLunitBand.program == program,
                AggLunitBand.metric_month >= start_month,
                AggLunitBand.metric_month <= end_month,
            )
        )
        count = 0
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            avg_days = raw.get("avg_report_days")
            self.db.execute(
                insert(AggLunitBand).values(
                    metric_month=_as_date(raw["metric_month"]).replace(day=1),
                    ue_id=ue_id,
                    program=str(raw.get("program") or program),
                    band_type=str(raw.get("band_type") or "")[:20],
                    band_label=str(raw.get("band_label") or "")[:40],
                    performed_count=int(raw.get("performed_count") or 0),
                    reported_count=int(raw.get("reported_count") or 0),
                    avg_report_days=Decimal(str(avg_days)) if avg_days is not None else None,
                    high_risk_count=int(raw.get("high_risk_count") or 0),
                )
            )
            count += 1
        return count

    def rebuild_mammography_birads(
        self, start_month: date, end_month: date, rows: list[dict]
    ) -> int:
        self.ensure_ue_catalog(rows)
        self.db.execute(
            delete(AggMammographyBirads).where(
                AggMammographyBirads.metric_month >= start_month,
                AggMammographyBirads.metric_month <= end_month,
            )
        )
        count = 0
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            self.db.execute(
                insert(AggMammographyBirads).values(
                    metric_month=_as_date(raw["metric_month"]).replace(day=1),
                    ue_id=ue_id,
                    birads_code=str(raw.get("birads_code") or "")[:10],
                    birads_description=str(raw.get("birads_description") or "")[:120],
                    study_count=int(raw.get("study_count") or 0),
                    reported_count=int(raw.get("reported_count") or 0),
                )
            )
            count += 1
        return count

    def rebuild_lunit_mammography(self, start_month: date, end_month: date, rows: list[dict]) -> int:
        self.ensure_ue_catalog(rows)
        self.db.execute(
            delete(AggLunitMammography).where(
                AggLunitMammography.metric_month >= start_month,
                AggLunitMammography.metric_month <= end_month,
            )
        )
        count = 0
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            avg_days = raw.get("avg_report_days")
            self.db.execute(
                insert(AggLunitMammography).values(
                    metric_month=_as_date(raw["metric_month"]).replace(day=1),
                    ue_id=ue_id,
                    priority_band=str(raw.get("priority_band") or "Sin IA")[:30],
                    performed_count=int(raw.get("performed_count") or 0),
                    reported_count=int(raw.get("reported_count") or 0),
                    avg_report_days=Decimal(str(avg_days)) if avg_days is not None else None,
                )
            )
            count += 1
        return count

    def rebuild_lunit_chest(self, start_month: date, end_month: date, rows: list[dict]) -> int:
        self.ensure_ue_catalog(rows)
        self.db.execute(
            delete(AggLunitChest).where(
                AggLunitChest.metric_month >= start_month,
                AggLunitChest.metric_month <= end_month,
            )
        )
        count = 0
        for raw in rows:
            ue_id = self._ue_id(raw.get("cod_ejecutora"))
            if ue_id is None:
                continue
            self.db.execute(
                insert(AggLunitChest).values(
                    metric_month=_as_date(raw["metric_month"]).replace(day=1),
                    ue_id=ue_id,
                    priority_band=str(raw.get("priority_band") or "Bajo riesgo")[:30],
                    performed_count=int(raw.get("performed_count") or 0),
                    reported_count=int(raw.get("reported_count") or 0),
                    high_risk_count=int(raw.get("high_risk_count") or 0),
                )
            )
            count += 1
        return count
