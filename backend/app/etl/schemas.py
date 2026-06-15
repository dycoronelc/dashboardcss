from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.etl.public_errors import public_etl_error_message


class EtlRunResponse(BaseModel):
    run_id: uuid.UUID
    job_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    window_start: datetime | None
    window_end: datetime | None
    extracted_count: int | None
    inserted_count: int | None
    updated_count: int | None
    skipped_count: int | None
    error_message: str | None
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {"from_attributes": True}

    @classmethod
    def from_run(cls, run) -> "EtlRunResponse":
        return cls(
            run_id=run.run_id,
            job_name=run.job_name,
            status=run.status,
            started_at=run.started_at,
            finished_at=run.finished_at,
            window_start=run.window_start,
            window_end=run.window_end,
            extracted_count=run.extracted_count,
            inserted_count=run.inserted_count,
            updated_count=run.updated_count,
            skipped_count=run.skipped_count,
            error_message=public_etl_error_message(run.status, run.error_message),
            metadata=run.metadata_ or {},
        )


class EtlRunListResponse(BaseModel):
    items: list[EtlRunResponse]
    total: int


class EtlTriggerResponse(BaseModel):
    run_id: uuid.UUID
    status: str
    message: str
    extracted_count: int
    inserted_count: int
    skipped_count: int
    aggregate_rows: int
