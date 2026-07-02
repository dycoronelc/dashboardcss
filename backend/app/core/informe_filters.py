"""Filtros allowlist compartidos para secciones del informe CSS."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Annotated

from fastapi import Depends, Query, Request

from app.core.deps import PasswordChangedUser
from app.core.exceptions import bad_request

INFORME_ALLOWED_PARAMS = frozenset(
    {
        "month_from",
        "month_to",
        "ue_id",
        "modality_id",
        "shift_code",
    }
)

FORBIDDEN_PARAM_PATTERN = re.compile(
    r"patient|cedula|cédula|identificacion|identificación|expediente|"
    r"patient_name|patient_id|mrn|documento",
    re.IGNORECASE,
)


@dataclass
class InformeFilters:
    month_from: date
    month_to: date
    ue_id: int | None = None
    modality_id: int | None = None
    shift_code: str | None = None

    def validate_range(self) -> None:
        if self.month_from > self.month_to:
            raise bad_request("month_from no puede ser posterior a month_to.")
        months = (self.month_to.year - self.month_from.year) * 12 + (
            self.month_to.month - self.month_from.month
        )
        if months > 60:
            raise bad_request("El rango mensual no puede superar 60 meses.")

    def base_params(self) -> dict:
        params: dict = {"month_from": self.month_from, "month_to": self.month_to}
        if self.ue_id is not None:
            params["ue_id"] = self.ue_id
        if self.modality_id is not None:
            params["modality_id"] = self.modality_id
        if self.shift_code is not None:
            params["shift_code"] = self.shift_code
        return params

    def shift_where(self, alias: str = "asp") -> tuple[str, dict]:
        clauses = [
            f"AND {alias}.metric_month >= :month_from",
            f"AND {alias}.metric_month <= :month_to",
        ]
        params = self.base_params()
        if self.ue_id is not None:
            clauses.append(f"AND {alias}.ue_id = :ue_id")
        if self.modality_id is not None:
            clauses.append(f"AND {alias}.modality_id = :modality_id")
        if self.shift_code is not None:
            clauses.append(f"AND {alias}.shift_code = :shift_code")
        return "\n".join(clauses), params

    def where_clauses(self, alias: str = "asp") -> tuple[str, dict]:
        return self.shift_where(alias)

    def month_where(self, alias: str = "t") -> tuple[str, dict]:
        clauses = [
            f"AND {alias}.metric_month >= :month_from",
            f"AND {alias}.metric_month <= :month_to",
        ]
        params = self.base_params()
        if self.ue_id is not None:
            clauses.append(f"AND {alias}.ue_id = :ue_id")
        return "\n".join(clauses), params


def reject_forbidden_params(request: Request, allowed: frozenset[str] = INFORME_ALLOWED_PARAMS) -> None:
    for key in request.query_params:
        if key in allowed:
            continue
        if FORBIDDEN_PARAM_PATTERN.search(key):
            raise bad_request(f"Filtro no permitido: {key}")
        raise bad_request(f"Parámetro de consulta no permitido: {key}")


def get_informe_filters(
    request: Request,
    _user: PasswordChangedUser,
    month_from: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    month_to: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    ue_id: int | None = Query(default=None),
    modality_id: int | None = Query(default=None),
    shift_code: str | None = Query(default=None, max_length=20),
) -> InformeFilters:
    reject_forbidden_params(request)
    today = date.today()
    resolved_to = _parse_month(month_to) if month_to else today.replace(day=1)
    resolved_from = _parse_month(month_from) if month_from else resolved_to
    filters = InformeFilters(
        month_from=resolved_from,
        month_to=resolved_to,
        ue_id=ue_id,
        modality_id=modality_id,
        shift_code=shift_code,
    )
    filters.validate_range()
    return filters


InformeFiltersDep = Annotated[InformeFilters, Depends(get_informe_filters)]


def _parse_month(value: str) -> date:
    try:
        year, month = value.split("-", 1)
        return date(int(year), int(month), 1)
    except ValueError as exc:
        raise bad_request("El mes debe tener formato YYYY-MM.") from exc
