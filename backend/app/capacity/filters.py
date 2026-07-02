"""Filtros allowlist para análisis de capacidad CSS."""

from app.core.informe_filters import (
    FORBIDDEN_PARAM_PATTERN,
    InformeFilters,
    InformeFiltersDep,
    get_informe_filters,
    reject_forbidden_params,
)

CapacityFilters = InformeFilters
CapacityFiltersDep = InformeFiltersDep
get_capacity_filters = get_informe_filters

__all__ = [
    "CapacityFilters",
    "CapacityFiltersDep",
    "FORBIDDEN_PARAM_PATTERN",
    "get_capacity_filters",
    "reject_forbidden_params",
]
