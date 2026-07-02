from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.etl.audit import EtlAudit
from app.etl.capacity_extractors import CapacityExtractor
from app.etl.capacity_loaders import CapacityLoader
from app.etl.oracle_client import OracleClient
from app.etl.public_errors import ETL_PUBLIC_ERROR_MESSAGE
from app.etl.windows import EtlWindow, window_from_lookback

logger = structlog.get_logger()


@dataclass
class CapacityEtlResult:
    job: str
    run_id: str
    status: str
    rows_processed: int
    message: str | None = None


def _month_window(reference: date) -> tuple[datetime, datetime, date]:
    month_start = reference.replace(day=1)
    if month_start.month == 12:
        next_month = month_start.replace(year=month_start.year + 1, month=1)
    else:
        next_month = month_start.replace(month=month_start.month + 1)
    return (
        datetime.combine(month_start, datetime.min.time()),
        datetime.combine(next_month, datetime.min.time()),
        month_start,
    )


def sync_executing_units(db: Session, settings: Settings | None = None) -> CapacityEtlResult:
    settings = settings or get_settings()
    audit = EtlAudit(db)
    run = audit.start(window_start=datetime.now(UTC), window_end=datetime.now(UTC))

    try:
        oracle = OracleClient(settings)
        if not oracle.ping():
            raise ConnectionError("No se pudo conectar a Oracle.")

        loader = CapacityLoader(db)
        loader.ensure_norm_catalog()
        rows = CapacityExtractor(oracle, settings).extract_executing_units()
        count, _ = loader.upsert_executing_units(rows)
        db.commit()

        audit.finish(
            status="SUCCESS",
            extracted_count=len(rows),
            inserted_count=count,
            metadata={"job": "sync_executing_units"},
        )
        return CapacityEtlResult("sync_executing_units", str(run.run_id), "SUCCESS", count)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("capacity_sync_ue_failed", error=str(exc))
        audit.finish(status="FAILED", error_message=str(exc)[:2000])
        return CapacityEtlResult(
            "sync_executing_units",
            str(run.run_id),
            "FAILED",
            0,
            ETL_PUBLIC_ERROR_MESSAGE,
        )


def run_monthly_capacity_snapshot(
    db: Session,
    reference_date: date | None = None,
    settings: Settings | None = None,
) -> CapacityEtlResult:
    settings = settings or get_settings()
    tz = ZoneInfo(settings.etl_timezone)
    ref = reference_date or datetime.now(tz).date()
    window_start, window_end, snapshot_month = _month_window(ref)

    audit = EtlAudit(db)
    run = audit.start(window_start=window_start, window_end=window_end)

    try:
        oracle = OracleClient(settings)
        if not oracle.ping():
            raise ConnectionError("No se pudo conectar a Oracle.")

        extractor = CapacityExtractor(oracle, settings)
        loader = CapacityLoader(db)
        loader.ensure_norm_catalog()
        loader.upsert_executing_units(extractor.extract_executing_units())

        rows = extractor.extract_monthly_snapshot(
            window_start.replace(tzinfo=None),
            window_end.replace(tzinfo=None),
        )
        count = loader.upsert_monthly_snapshot(snapshot_month, rows)
        db.commit()

        audit.finish(
            status="SUCCESS",
            extracted_count=len(rows),
            inserted_count=count,
            metadata={
                "job": "monthly_capacity_snapshot",
                "snapshot_month": snapshot_month.isoformat(),
            },
        )
        return CapacityEtlResult("monthly_capacity_snapshot", str(run.run_id), "SUCCESS", count)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("capacity_monthly_snapshot_failed", error=str(exc))
        audit.finish(status="FAILED", error_message=str(exc)[:2000])
        return CapacityEtlResult(
            "monthly_capacity_snapshot",
            str(run.run_id),
            "FAILED",
            0,
            ETL_PUBLIC_ERROR_MESSAGE,
        )


def run_shift_production_etl(
    db: Session,
    *,
    window: EtlWindow | None = None,
    lookback_days: int | None = None,
    settings: Settings | None = None,
) -> CapacityEtlResult:
    settings = settings or get_settings()
    win = window if window is not None else window_from_lookback(lookback_days, settings)
    window_start = win.window_start
    window_end = win.window_end
    start_month = win.start_month
    end_month = win.end_month

    audit = EtlAudit(db)
    run = audit.start(window_start=window_start, window_end=window_end)

    try:
        oracle = OracleClient(settings)
        if not oracle.ping():
            raise ConnectionError("No se pudo conectar a Oracle.")

        loader = CapacityLoader(db)
        loader.ensure_norm_catalog()

        rows = CapacityExtractor(oracle, settings).extract_shift_production(
            window_start.replace(tzinfo=None),
            window_end.replace(tzinfo=None),
        )
        count = loader.rebuild_shift_production(start_month, end_month, rows)
        db.commit()

        audit.finish(
            status="SUCCESS",
            extracted_count=len(rows),
            inserted_count=count,
            metadata={
                "job": "shift_production",
                "start_month": start_month.isoformat(),
                "end_month": end_month.isoformat(),
            },
        )
        return CapacityEtlResult("shift_production", str(run.run_id), "SUCCESS", count)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("shift_production_etl_failed", error=str(exc))
        audit.finish(status="FAILED", error_message=str(exc)[:2000])
        return CapacityEtlResult(
            "shift_production",
            str(run.run_id),
            "FAILED",
            0,
            ETL_PUBLIC_ERROR_MESSAGE,
        )


def run_capacity_etl_job(
    job: str,
    *,
    window: EtlWindow | None = None,
    lookback_days: int | None = None,
    reference_date: date | None = None,
) -> CapacityEtlResult:
    db = SessionLocal()
    try:
        if job == "sync-ue":
            return sync_executing_units(db)
        if job == "monthly-snapshot":
            return run_monthly_capacity_snapshot(db, reference_date=reference_date)
        if job == "shift-production":
            return run_shift_production_etl(db, window=window, lookback_days=lookback_days)
        raise ValueError(f"Job desconocido: {job}")
    finally:
        db.close()
