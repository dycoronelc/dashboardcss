import uuid

from fastapi import APIRouter, BackgroundTasks, Query, Request

from app.audit.service import log_event
from app.core.deps import AdminUser, DbSession, get_client_ip
from app.etl import schemas
from app.etl.pipeline import run_etl
from sqlalchemy import func, select

from app.models.etl import EtlRun

router = APIRouter(prefix="/api/v1/etl", tags=["etl"])


@router.get("/runs", response_model=schemas.EtlRunListResponse)
def list_etl_runs(
    _admin: AdminUser,
    db: DbSession,
    limit: int = Query(default=20, ge=1, le=100),
):
    total = db.scalar(select(func.count()).select_from(EtlRun)) or 0
    runs = db.scalars(select(EtlRun).order_by(EtlRun.started_at.desc()).limit(limit)).all()
    return schemas.EtlRunListResponse(
        items=[schemas.EtlRunResponse.from_run(r) for r in runs],
        total=total,
    )


@router.get("/runs/{run_id}", response_model=schemas.EtlRunResponse)
def get_etl_run(run_id: uuid.UUID, _admin: AdminUser, db: DbSession):
    run = db.get(EtlRun, run_id)
    if run is None:
        from app.core.exceptions import not_found

        raise not_found("Corrida ETL no encontrada.")
    return schemas.EtlRunResponse.from_run(run)


@router.post("/run", response_model=schemas.EtlTriggerResponse)
def trigger_etl(
    admin: AdminUser,
    request: Request,
    db: DbSession,
    background_tasks: BackgroundTasks,
    lookback_days: int | None = Query(default=None, ge=1, le=365),
    async_run: bool = Query(default=False, description="Ejecutar en segundo plano"),
):
    log_event(
        db,
        event_type="etl_triggered",
        user_id=admin.user_id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
        details={"lookback_days": lookback_days, "async_run": async_run},
    )
    if async_run:
        from app.core.database import SessionLocal

        def _job():
            session = SessionLocal()
            try:
                run_etl(session, lookback_days=lookback_days)
            finally:
                session.close()

        background_tasks.add_task(_job)
        return schemas.EtlTriggerResponse(
            run_id=uuid.uuid4(),
            status="RUNNING",
            message="ETL iniciado en segundo plano.",
            extracted_count=0,
            inserted_count=0,
            skipped_count=0,
            aggregate_rows=0,
        )

    result = run_etl(db, lookback_days=lookback_days)
    return schemas.EtlTriggerResponse(
        run_id=uuid.UUID(result.run_id),
        status=result.status,
        message=result.message or "ETL finalizado.",
        extracted_count=result.extracted_count,
        inserted_count=result.inserted_count,
        skipped_count=result.skipped_count,
        aggregate_rows=result.aggregate_rows,
    )
