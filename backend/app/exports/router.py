from fastapi import APIRouter, Request
from fastapi.responses import Response

from app.audit.service import log_event
from app.core.deps import DbSession, ExportUser, get_client_ip
from app.core.exceptions import bad_request
from app.dashboard.filters import DashboardFiltersDep
from app.exports.service import EXPORT_REPORTS, ExportService

router = APIRouter(prefix="/api/v1/exports", tags=["exports"])


@router.get("/{report}.csv")
def export_csv(
    report: str,
    request: Request,
    user: ExportUser,
    db: DbSession,
    filters: DashboardFiltersDep,
):
    normalized = report.removesuffix(".csv") if report.endswith(".csv") else report
    if normalized not in EXPORT_REPORTS:
        raise bad_request(
            f"Reporte no válido. Opciones: {', '.join(sorted(EXPORT_REPORTS))}"
        )

    svc = ExportService(db)
    try:
        content, filename = svc.build_csv(normalized, filters)
    except ValueError as exc:
        raise bad_request(str(exc)) from exc

    log_event(
        db,
        event_type="export_csv",
        user_id=user.user_id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
        resource_type="export",
        resource_id=normalized,
        details={
            "format": "csv",
            "date_from": str(filters.date_from),
            "date_to": str(filters.date_to),
            "filters": {
                k: v
                for k, v in filters.base_params().items()
                if k not in ("date_from", "date_to")
            },
        },
    )

    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
