from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import structlog
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal
from app.etl.aggregates import rebuild_daily_aggregates
from app.etl.audit import EtlAudit
from app.etl.dimensions import DimensionRegistry
from app.etl.extractors import StudyExtractor
from app.etl.loaders import FactLoader
from app.etl.oracle_client import OracleClient
from app.etl.public_errors import ETL_PUBLIC_ERROR_MESSAGE
from app.etl.transformers import StudyTransformer

logger = structlog.get_logger()


@dataclass
class EtlResult:
    run_id: str
    status: str
    extracted_count: int
    inserted_count: int
    skipped_count: int
    aggregate_rows: int
    window_start: datetime
    window_end: datetime
    message: str | None = None


def compute_window(
    lookback_days: int | None = None,
    settings: Settings | None = None,
) -> tuple[datetime, datetime, date, date]:
    settings = settings or get_settings()
    days = lookback_days if lookback_days is not None else settings.etl_lookback_days
    tz = ZoneInfo(settings.etl_timezone)
    now_local = datetime.now(tz)
    window_end = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    window_start = window_end - timedelta(days=days)
    start_date = window_start.date()
    end_date = (window_end - timedelta(days=1)).date()
    if end_date < start_date:
        end_date = start_date
    return window_start, window_end, start_date, end_date


def run_etl(
    db: Session,
    *,
    lookback_days: int | None = None,
    settings: Settings | None = None,
) -> EtlResult:
    settings = settings or get_settings()
    window_start, window_end, start_date, end_date = compute_window(lookback_days, settings)
    audit = EtlAudit(db)
    run = audit.start(window_start=window_start, window_end=window_end)

    extracted = 0
    inserted = 0
    skipped = 0
    aggregate_rows = 0

    try:
        oracle = OracleClient(settings)
        if not oracle.ping():
            raise ConnectionError("No se pudo conectar a Oracle.")

        extractor = StudyExtractor(oracle, settings)
        studies_raw, radiologists, technologists = extractor.extract_all(
            window_start.replace(tzinfo=None),
            window_end.replace(tzinfo=None),
        )
        extracted = len(studies_raw)

        transformer = StudyTransformer(settings)
        merged = transformer.merge_staff(studies_raw, radiologists, technologists)
        transformed, stats = transformer.transform_batch(merged)
        skipped = stats.skipped_unknown_site + stats.skipped_missing_key

        registry = DimensionRegistry(db, settings)
        loader = FactLoader(db, registry, settings)
        loader.upsert_batch(transformed)
        inserted = len(transformed)
        db.commit()

        aggregate_rows = rebuild_daily_aggregates(db, start_date, end_date)
        db.commit()

        status = "SUCCESS"
        if skipped > 0 and extracted > 0 and (skipped / extracted) > 0.05:
            status = "PARTIAL"

        audit.finish(
            status=status,
            extracted_count=extracted,
            inserted_count=inserted,
            updated_count=0,
            skipped_count=skipped,
            metadata={
                "invalid_tat": stats.invalid_tat,
                "transformed": stats.transformed,
                "aggregate_rows": aggregate_rows,
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
            },
        )

        logger.info(
            "etl_completed",
            run_id=str(run.run_id),
            status=status,
            extracted=extracted,
            inserted=inserted,
            skipped=skipped,
        )

        return EtlResult(
            run_id=str(run.run_id),
            status=status,
            extracted_count=extracted,
            inserted_count=inserted,
            skipped_count=skipped,
            aggregate_rows=aggregate_rows,
            window_start=window_start,
            window_end=window_end,
        )

    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.exception("etl_failed", error=str(exc))
        audit.finish(
            status="FAILED",
            extracted_count=extracted,
            inserted_count=inserted,
            skipped_count=skipped,
            error_message=str(exc)[:2000],
        )
        return EtlResult(
            run_id=str(run.run_id),
            status="FAILED",
            extracted_count=extracted,
            inserted_count=inserted,
            skipped_count=skipped,
            aggregate_rows=aggregate_rows,
            window_start=window_start,
            window_end=window_end,
            message=ETL_PUBLIC_ERROR_MESSAGE,
        )


def run_etl_job(lookback_days: int | None = None) -> EtlResult:
    db = SessionLocal()
    try:
        return run_etl(db, lookback_days=lookback_days)
    finally:
        db.close()
