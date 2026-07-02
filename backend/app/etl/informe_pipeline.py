from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import structlog
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.etl.audit import EtlAudit
from app.etl.informe_extractors import InformeExtractor
from app.etl.informe_loaders import InformeLoader
from app.etl.oracle_client import OracleClient
from app.etl.public_errors import ETL_PUBLIC_ERROR_MESSAGE
from app.etl.windows import (
    EtlWindow,
    iter_months,
    month_end_date,
    window_from_lookback,
    window_from_months,
)

logger = structlog.get_logger()


@dataclass
class InformeEtlResult:
    job: str
    run_id: str
    status: str
    rows_processed: int
    message: str | None = None


def _resolve_window(
    window: EtlWindow | None,
    lookback_days: int | None,
    settings: Settings,
) -> EtlWindow:
    if window is not None:
        return window
    return window_from_lookback(lookback_days, settings)


def run_informe_job(
    db: Session,
    job: str,
    *,
    window: EtlWindow | None = None,
    lookback_days: int | None = None,
    settings: Settings | None = None,
) -> InformeEtlResult:
    settings = settings or get_settings()
    win = _resolve_window(window, lookback_days, settings)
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

        extractor = InformeExtractor(oracle, settings)
        loader = InformeLoader(db)
        count = 0

        if job == "productividad-puntos":
            rows = extractor.extract_points_monthly(window_start, window_end)
            count = loader.rebuild_points_monthly(start_month, end_month, rows)
        elif job == "tiempos-mamas":
            rows = extractor.extract_mammography_timing(window_start, window_end)
            count = loader.rebuild_mammography_timing(start_month, end_month, rows)
        elif job == "rfm":
            # RFM es un snapshot por mes: se reconstruye mes a mes dentro del rango.
            count = _rebuild_rfm_range(extractor, loader, start_month, end_month)
        elif job == "lunit-mamas":
            rows = extractor.extract_lunit_mammography(window_start, window_end)
            count = loader.rebuild_lunit_mammography(start_month, end_month, rows)
            band_rows = extractor.extract_lunit_mammography_bands(window_start, window_end)
            count += loader.rebuild_lunit_bands("MAMAS", start_month, end_month, band_rows)
            birads_rows = extractor.extract_mammography_birads(window_start, window_end)
            count += loader.rebuild_mammography_birads(start_month, end_month, birads_rows)
        elif job == "lunit-chest":
            rows = extractor.extract_lunit_chest(window_start, window_end)
            count = loader.rebuild_lunit_chest(start_month, end_month, rows)
            band_rows = extractor.extract_lunit_chest_bands(window_start, window_end)
            count += loader.rebuild_lunit_bands("CHEST", start_month, end_month, band_rows)
        else:
            raise ValueError(f"Job informe desconocido: {job}")

        db.commit()
        audit.finish(
            status="SUCCESS",
            extracted_count=count,
            inserted_count=count,
            metadata={
                "job": job,
                "start_month": start_month.isoformat(),
                "end_month": end_month.isoformat(),
            },
        )
        return InformeEtlResult(job, str(run.run_id), "SUCCESS", count)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("informe_etl_failed", job=job, error=str(exc))
        audit.finish(status="FAILED", error_message=str(exc)[:2000])
        return InformeEtlResult(job, str(run.run_id), "FAILED", 0, ETL_PUBLIC_ERROR_MESSAGE)


def _rebuild_rfm_range(
    extractor: InformeExtractor,
    loader: InformeLoader,
    start_month,
    end_month,
) -> int:
    total = 0
    for month in iter_months(start_month, end_month):
        month_window = window_from_months(month, month)
        as_of = datetime.combine(month_end_date(month), datetime.min.time())
        rows = extractor.extract_rfm(
            month_window.window_start, month_window.window_end, as_of
        )
        total += loader.rebuild_rfm(month, rows)
        rad_rows = extractor.extract_rfm_radiologists(
            month_window.window_start, month_window.window_end
        )
        total += loader.rebuild_rfm_radiologists(month, rad_rows)
    return total


def run_informe_all(
    *,
    window: EtlWindow | None = None,
    lookback_days: int | None = None,
) -> list[InformeEtlResult]:
    jobs = ["productividad-puntos", "tiempos-mamas", "rfm", "lunit-mamas", "lunit-chest"]
    results: list[InformeEtlResult] = []
    for job in jobs:
        db = SessionLocal()
        try:
            results.append(
                run_informe_job(db, job, window=window, lookback_days=lookback_days)
            )
        finally:
            db.close()
    return results


def run_informe_etl_job(job: str, *, lookback_days: int | None = None) -> InformeEtlResult:
    db = SessionLocal()
    try:
        if job == "informe-all":
            steps = run_informe_all(lookback_days=lookback_days)
            failed = [s for s in steps if s.status != "SUCCESS"]
            status = "SUCCESS" if not failed else "FAILED"
            rows = sum(s.rows_processed for s in steps)
            return InformeEtlResult("informe-all", steps[-1].run_id if steps else "", status, rows)
        return run_informe_job(db, job, lookback_days=lookback_days)
    finally:
        db.close()
