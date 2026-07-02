from fastapi import APIRouter

from app.core.deps import DbSession, PasswordChangedUser
from app.core.informe_filters import InformeFiltersDep
from app.informe import schemas
from app.informe.service import InformeService

router = APIRouter(prefix="/api/v1/informe", tags=["informe"])


def _svc(db: DbSession) -> InformeService:
    return InformeService(db)


@router.get("/filters/options", response_model=schemas.InformeFilterOptionsResponse)
def filter_options(_user: PasswordChangedUser, db: DbSession):
    return _svc(db).get_filter_options()


@router.get("/productividad-puntos/summary", response_model=schemas.ProductividadPuntosSummary)
def productividad_puntos(_user: PasswordChangedUser, db: DbSession, filters: InformeFiltersDep):
    return _svc(db).productividad_puntos(filters)


@router.get("/tiempos-mamas/summary", response_model=schemas.TiemposMamasSummary)
def tiempos_mamas(_user: PasswordChangedUser, db: DbSession, filters: InformeFiltersDep):
    return _svc(db).tiempos_mamas(filters)


@router.get("/rfm/summary", response_model=schemas.RfmSummary)
def rfm(_user: PasswordChangedUser, db: DbSession, filters: InformeFiltersDep):
    return _svc(db).rfm(filters)


@router.get("/rfm/radiologists/summary", response_model=schemas.RfmRadiologistSummary)
def rfm_radiologists(_user: PasswordChangedUser, db: DbSession, filters: InformeFiltersDep):
    return _svc(db).rfm_radiologists(filters)


@router.get("/turnos/summary", response_model=schemas.TurnosSummary)
def turnos(_user: PasswordChangedUser, db: DbSession, filters: InformeFiltersDep):
    return _svc(db).turnos(filters)


@router.get("/mamas/summary", response_model=schemas.MamasClinicaSummary)
def mamas(_user: PasswordChangedUser, db: DbSession, filters: InformeFiltersDep):
    return _svc(db).mamas(filters)


@router.get("/tuberculosis/summary", response_model=schemas.TuberculosisClinicaSummary)
def tuberculosis(_user: PasswordChangedUser, db: DbSession, filters: InformeFiltersDep):
    return _svc(db).tuberculosis(filters)
