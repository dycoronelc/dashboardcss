from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

from app.core.config import Settings, get_settings
from app.etl import queries
from app.etl.oracle_client import OracleClient

logger = structlog.get_logger()


class StudyExtractor:
    def __init__(
        self,
        oracle: OracleClient | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.oracle = oracle or OracleClient()
        self.settings = settings or get_settings()

    def _base_params(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> dict[str, Any]:
        _, mod_params = queries.build_modality_filter(self.settings.excluded_modality_codes)
        _, pc_params = queries.build_patient_class_filter(self.settings.patient_class_keys)
        return {
            "window_start": window_start,
            "window_end": window_end,
            **mod_params,
            **pc_params,
        }

    def extract_studies(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> list[dict[str, Any]]:
        sql = queries.build_studies_sql(
            self.settings.excluded_modality_codes,
            self.settings.oracle_reporting_view_safe,
            self.settings.patient_class_keys,
        )
        params = self._base_params(window_start, window_end)
        rows = self.oracle.fetch_all(sql, params)
        logger.info("oracle_studies_extracted", count=len(rows))
        return rows

    def extract_radiologists(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> list[dict[str, Any]]:
        params = self._base_params(window_start, window_end)
        sql = queries.build_radiologists_sql(
            self.settings.excluded_modality_codes,
            self.settings.patient_class_keys,
        )
        rows = self.oracle.fetch_all(sql, params)
        logger.info("oracle_radiologists_extracted", count=len(rows))
        return rows

    def extract_technologists(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> list[dict[str, Any]]:
        params = self._base_params(window_start, window_end)
        sql = queries.build_technologists_sql(
            self.settings.excluded_modality_codes,
            self.settings.patient_class_keys,
        )
        rows = self.oracle.fetch_all(sql, params)
        logger.info("oracle_technologists_extracted", count=len(rows))
        return rows

    def extract_all(
        self,
        window_start: datetime,
        window_end: datetime,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        studies = self.extract_studies(window_start, window_end)
        radiologists = self.extract_radiologists(window_start, window_end)
        technologists = self.extract_technologists(window_start, window_end)
        return studies, radiologists, technologists
