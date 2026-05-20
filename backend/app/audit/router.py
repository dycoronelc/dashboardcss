from fastapi import APIRouter, Query

from app.audit import schemas
from app.audit.service import list_events
from app.core.deps import AdminUser, DbSession

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("/events", response_model=schemas.AuditEventListResponse)
def get_audit_events(
    _admin: AdminUser,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    event_type: str | None = Query(default=None, max_length=60),
):
    items, total = list_events(db, limit=limit, offset=offset, event_type=event_type)
    return schemas.AuditEventListResponse(
        items=[schemas.AuditEventResponse.model_validate(e) for e in items],
        total=total,
    )
