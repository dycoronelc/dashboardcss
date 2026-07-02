from fastapi import APIRouter

from app.capacity.filters import CapacityFilters, CapacityFiltersDep
from app.capacity import schemas
from app.capacity.service import CapacityService
from app.core.deps import DbSession, PasswordChangedUser

router = APIRouter(prefix="/api/v1/capacity", tags=["capacity"])


def _svc(db: DbSession) -> CapacityService:
    return CapacityService(db)


@router.get("/filters/options", response_model=schemas.CapacityFilterOptionsResponse)
def filter_options(_user: PasswordChangedUser, db: DbSession):
    return _svc(db).get_filter_options()


@router.get("/summary", response_model=schemas.CapacitySummaryResponse)
def summary(_user: PasswordChangedUser, db: DbSession, filters: CapacityFiltersDep):
    return _svc(db).get_summary(filters)


@router.post("/scenario", response_model=schemas.CapacityScenarioResponse)
def scenario(
    body: schemas.CapacityScenarioRequest,
    _user: PasswordChangedUser,
    db: DbSession,
    filters: CapacityFiltersDep,
):
    merged = CapacityFilters(
        month_from=filters.month_from,
        month_to=filters.month_to,
        ue_id=body.ue_id if body.ue_id is not None else filters.ue_id,
        modality_id=body.modality_id if body.modality_id is not None else filters.modality_id,
        shift_code=body.shift_code if body.shift_code is not None else filters.shift_code,
    )
    merged.validate_range()
    return _svc(db).simulate_scenario(merged, body)
