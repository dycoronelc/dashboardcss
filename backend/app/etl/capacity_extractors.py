from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

from app.core.config import Settings, get_settings
from app.etl.capacity_queries import (
    build_executing_units_sql,
    build_monthly_snapshot_sql,
    build_shift_production_sql,
)
from app.etl.oracle_client import OracleClient

logger = structlog.get_logger()


class CapacityExtractor:
    def __init__(
        self,
        oracle: OracleClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.oracle = oracle or OracleClient()
        self.settings = settings or get_settings()

    def extract_executing_units(self) -> list[dict[str, Any]]:
        sql, params = build_executing_units_sql()
        rows = self.oracle.fetch_all(sql, params)
        logger.info("oracle_executing_units_extracted", count=len(rows))
        return rows

    def extract_monthly_snapshot(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> list[dict[str, Any]]:
        sql, filter_params = build_monthly_snapshot_sql(
            self.settings.excluded_modality_codes,
        )
        params = {
            "window_start": window_start,
            "window_end": window_end,
            **filter_params,
        }
        rows = self.oracle.fetch_all(sql, params)
        logger.info("oracle_capacity_snapshot_extracted", count=len(rows))
        return rows

    def extract_shift_production(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> list[dict[str, Any]]:
        sql, filter_params = build_shift_production_sql(
            self.settings.excluded_modality_codes,
        )
        params = {
            "window_start": window_start,
            "window_end": window_end,
            **filter_params,
        }
        rows = self.oracle.fetch_all(sql, params)
        logger.info("oracle_shift_production_extracted", count=len(rows))
        return rows
