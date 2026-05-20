from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.etl import EtlRun


class EtlAudit:
    def __init__(self, db: Session, job_name: str = "nightly_imaging_etl") -> None:
        self.db = db
        self.job_name = job_name
        self.run: EtlRun | None = None

    def start(
        self,
        *,
        window_start: datetime,
        window_end: datetime,
    ) -> EtlRun:
        self.run = EtlRun(
            job_name=self.job_name,
            status="RUNNING",
            window_start=window_start,
            window_end=window_end,
            metadata_={},
        )
        self.db.add(self.run)
        self.db.commit()
        self.db.refresh(self.run)
        return self.run

    def finish(
        self,
        *,
        status: str,
        extracted_count: int = 0,
        inserted_count: int = 0,
        updated_count: int = 0,
        skipped_count: int = 0,
        error_message: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> EtlRun:
        if self.run is None:
            raise RuntimeError("ETL run no iniciada.")
        self.run.status = status
        self.run.finished_at = datetime.now(UTC)
        self.run.extracted_count = extracted_count
        self.run.inserted_count = inserted_count
        self.run.updated_count = updated_count
        self.run.skipped_count = skipped_count
        self.run.error_message = error_message
        if metadata:
            self.run.metadata_ = {**self.run.metadata_, **metadata}
        self.db.commit()
        self.db.refresh(self.run)
        return self.run
