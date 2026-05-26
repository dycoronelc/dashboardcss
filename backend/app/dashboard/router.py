from fastapi import APIRouter

from app.core.deps import DbSession, PasswordChangedUser
from app.dashboard.filters import DashboardFiltersDep
from app.dashboard import schemas
from app.dashboard.service import DashboardService

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


def _svc(db: DbSession) -> DashboardService:
    return DashboardService(db)


@router.get("/filters/options", response_model=schemas.FilterOptionsResponse)
def filter_options(user: PasswordChangedUser, db: DbSession):
    return _svc(db).get_filter_options(user)


@router.get("/summary", response_model=schemas.DashboardSummaryResponse)
def summary(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_summary(filters)


@router.get("/trends/daily", response_model=list[schemas.DailyTrendPoint])
def trends_daily(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_trends_daily(filters)


@router.get("/trends/monthly", response_model=list[schemas.MonthlyTrendPoint])
def trends_monthly(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_trends_monthly(filters)


@router.get("/modalities", response_model=list[schemas.ModalityMetric])
def modalities(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_modalities(filters)


@router.get("/sites", response_model=list[schemas.SiteMetric])
def sites(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_sites(filters)


@router.get("/timeliness", response_model=schemas.TimelinessResponse)
def timeliness(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_timeliness(filters)


@router.get("/sla-compliance", response_model=schemas.SlaComplianceResponse)
def sla_compliance(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_sla_compliance(filters)


@router.get("/productivity/radiologists", response_model=list[schemas.StaffProductivityRow])
def productivity_radiologists(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_productivity_radiologists(filters)


@router.get("/productivity/technologists", response_model=list[schemas.StaffProductivityRow])
def productivity_technologists(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_productivity_technologists(filters)


@router.get("/equipment-utilization", response_model=list[schemas.EquipmentUtilizationRow])
def equipment_utilization(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_equipment_utilization(filters)


@router.get("/addendums", response_model=schemas.AddendumsResponse)
def addendums(_user: PasswordChangedUser, db: DbSession, filters: DashboardFiltersDep):
    return _svc(db).get_addendums(filters)
