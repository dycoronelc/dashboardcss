from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent


def log_event(
    db: Session,
    *,
    event_type: str,
    user_id: uuid.UUID | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
    commit: bool = True,
) -> AuditEvent:
    event = AuditEvent(
        event_type=event_type,
        user_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
    )
    db.add(event)
    if commit:
        db.commit()
    return event


def list_events(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
    event_type: str | None = None,
) -> tuple[list[AuditEvent], int]:
    base = select(AuditEvent)
    count_q = select(func.count()).select_from(AuditEvent)
    if event_type:
        base = base.where(AuditEvent.event_type == event_type)
        count_q = count_q.where(AuditEvent.event_type == event_type)
    total = db.scalar(count_q) or 0
    rows = db.scalars(
        base.order_by(AuditEvent.created_at.desc()).offset(offset).limit(limit)
    ).all()
    return list(rows), int(total)
