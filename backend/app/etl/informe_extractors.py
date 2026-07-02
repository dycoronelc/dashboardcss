from __future__ import annotations

from datetime import datetime

from app.core.config import Settings
from app.etl.informe_sql import (
    BIRADS_MAMMOGRAPHY_SQL,
    LUNIT_CHEST_BANDS_SQL,
    LUNIT_CHEST_SQL,
    LUNIT_MAMAS_BANDS_SQL,
    LUNIT_MAMMOGRAPHY_SQL,
    MAMMOGRAPHY_TIMING_SQL,
    POINTS_MONTHLY_SQL,
    RFM_PROCEDURE_SQL,
    RFM_RADIOLOGIST_SQL,
)
from app.etl.oracle_client import OracleClient


class InformeExtractor:
    def __init__(self, oracle: OracleClient, settings: Settings | None = None) -> None:
        self.oracle = oracle
        self.settings = settings

    def extract_points_monthly(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            POINTS_MONTHLY_SQL,
            {"window_start": window_start, "window_end": window_end},
        )

    def extract_mammography_timing(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            MAMMOGRAPHY_TIMING_SQL,
            {"window_start": window_start, "window_end": window_end},
        )

    def extract_rfm(
        self, window_start: datetime, window_end: datetime, as_of_date: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            RFM_PROCEDURE_SQL,
            {
                "window_start": window_start,
                "window_end": window_end,
                "as_of_date": as_of_date,
            },
        )

    def extract_rfm_radiologists(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            RFM_RADIOLOGIST_SQL,
            {"window_start": window_start, "window_end": window_end},
        )

    def extract_lunit_mammography_bands(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            LUNIT_MAMAS_BANDS_SQL,
            {"window_start": window_start, "window_end": window_end},
        )

    def extract_lunit_chest_bands(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            LUNIT_CHEST_BANDS_SQL,
            {"window_start": window_start, "window_end": window_end},
        )

    def extract_mammography_birads(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            BIRADS_MAMMOGRAPHY_SQL,
            {"window_start": window_start, "window_end": window_end},
        )

    def extract_lunit_mammography(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            LUNIT_MAMMOGRAPHY_SQL,
            {"window_start": window_start, "window_end": window_end},
        )

    def extract_lunit_chest(
        self, window_start: datetime, window_end: datetime
    ) -> list[dict]:
        return self.oracle.fetch_all(
            LUNIT_CHEST_SQL,
            {"window_start": window_start, "window_end": window_end},
        )
