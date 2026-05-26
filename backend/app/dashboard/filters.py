"""Filtros permitidos para el dashboard (allowlist)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Annotated

from fastapi import Depends, Query, Request

from app.core.deps import PasswordChangedUser, can_use_staff_filters
from app.core.exceptions import bad_request

ALLOWED_QUERY_PARAMS = frozenset(
    {
        "date_from",
        "date_to",
        "site_id",
        "modality_id",
        "patient_class_id",
        "study_id",
        "equipment_id",
        "radiologist_id",
        "technologist_id",
        "status_group",
    }
)

FORBIDDEN_PARAM_PATTERN = re.compile(
    r"patient|cedula|cédula|identificacion|identificación|expediente|"
    r"patient_name|patient_id|mrn|documento",
    re.IGNORECASE,
)


@dataclass
class DashboardFilters:
    date_from: date
    date_to: date
    site_id: int | None = None
    modality_id: int | None = None
    patient_class_id: int | None = None
    study_id: int | None = None
    equipment_id: int | None = None
    radiologist_id: int | None = None
    technologist_id: int | None = None
    status_group: str | None = None

    def validate_range(self) -> None:
        if self.date_from > self.date_to:
            raise bad_request("date_from no puede ser posterior a date_to.")
        max_days = 366 * 3
        if (self.date_to - self.date_from).days > max_days:
            raise bad_request(f"El rango de fechas no puede superar {max_days} días.")

    def base_params(self) -> dict:
        return {"date_from": self.date_from, "date_to": self.date_to}

    def audit_payload(self) -> dict:
        payload: dict = {
            "date_from": str(self.date_from),
            "date_to": str(self.date_to),
        }
        for key in (
            "site_id",
            "modality_id",
            "patient_class_id",
            "study_id",
            "equipment_id",
            "radiologist_id",
            "technologist_id",
            "status_group",
        ):
            value = getattr(self, key)
            if value is not None:
                payload[key] = value
        return payload

    def agg_where_clauses(self, alias: str = "a") -> tuple[str, dict]:
        """Cláusulas AND dinámicas (evita parámetros NULL ambiguos en PostgreSQL)."""
        clauses: list[str] = []
        params = self.base_params()
        mapping = {
            "site_id": (f"{alias}.site_id", self.site_id),
            "modality_id": (f"{alias}.modality_id", self.modality_id),
            "patient_class_id": (f"{alias}.patient_class_id", self.patient_class_id),
            "study_id": (f"{alias}.study_id", self.study_id),
            "equipment_id": (f"{alias}.equipment_id", self.equipment_id),
        }
        for key, (column, value) in mapping.items():
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        return "\n".join(clauses), params

    def fact_where_clauses(self) -> tuple[str, dict]:
        clauses: list[str] = []
        params = self.base_params()
        mapping = {
            "site_id": ("f.site_id", self.site_id),
            "modality_id": ("f.modality_id", self.modality_id),
            "patient_class_id": ("f.patient_class_id", self.patient_class_id),
            "study_id": ("f.study_id", self.study_id),
            "equipment_id": ("f.equipment_id", self.equipment_id),
            "radiologist_id": ("f.radiologist_id", self.radiologist_id),
            "technologist_id": ("f.technologist_id", self.technologist_id),
        }
        for key, (column, value) in mapping.items():
            if value is not None:
                clauses.append(f"AND {column} = :{key}")
                params[key] = value
        if self.status_group is not None:
            clauses.append("AND ds.status_group = :status_group")
            params["status_group"] = self.status_group
        return "\n".join(clauses), params

    def uses_fact_table(self) -> bool:
        return bool(
            self.status_group
            or self.radiologist_id is not None
            or self.technologist_id is not None
        )


def reject_forbidden_params(request: Request) -> None:
    for key in request.query_params:
        if key in ALLOWED_QUERY_PARAMS:
            continue
        if FORBIDDEN_PARAM_PATTERN.search(key):
            raise bad_request(f"Filtro no permitido: {key}")
        raise bad_request(f"Parámetro de consulta no permitido: {key}")


def get_dashboard_filters(
    request: Request,
    _user: PasswordChangedUser,
    date_from: date | None = Query(default=None, description="Inicio inclusive (YYYY-MM-DD)"),
    date_to: date | None = Query(default=None, description="Fin inclusive (YYYY-MM-DD)"),
    site_id: int | None = Query(default=None),
    modality_id: int | None = Query(default=None),
    patient_class_id: int | None = Query(default=None),
    study_id: int | None = Query(default=None),
    equipment_id: int | None = Query(default=None),
    radiologist_id: int | None = Query(default=None),
    technologist_id: int | None = Query(default=None),
    status_group: str | None = Query(default=None, max_length=60),
) -> DashboardFilters:
    reject_forbidden_params(request)
    today = date.today()
    resolved_to = date_to or today
    resolved_from = date_from or (resolved_to - timedelta(days=30))

    filters = DashboardFilters(
        date_from=resolved_from,
        date_to=resolved_to,
        site_id=site_id,
        modality_id=modality_id,
        patient_class_id=patient_class_id,
        study_id=study_id,
        equipment_id=equipment_id,
        radiologist_id=radiologist_id,
        technologist_id=technologist_id,
        status_group=status_group,
    )
    filters.validate_range()

    if not can_use_staff_filters(_user):
        if radiologist_id is not None or technologist_id is not None:
            raise bad_request("No autorizado para filtrar por personal clínico.")

    return filters


DashboardFiltersDep = Annotated[DashboardFilters, Depends(get_dashboard_filters)]
