"""Construcción segura de consultas Oracle para capacidad CSS."""

from __future__ import annotations

import re

from app.etl.capacity_sql import (
    EXECUTING_UNITS_SQL,
    MONTHLY_SNAPSHOT_SQL,
    SHIFT_PRODUCTION_SQL,
)

_MODALITY_CODE = re.compile(r"^[A-Z0-9]{1,4}$")


def build_modality_filter(excluded: set[str]) -> tuple[str, dict]:
    if not excluded:
        return "", {}
    params: dict[str, str] = {}
    clauses: list[str] = []
    for idx, code in enumerate(sorted(excluded)):
        if not _MODALITY_CODE.match(code):
            raise ValueError(f"Código de modalidad no válido: {code}")
        key = f"excl{idx}"
        params[key] = code
        clauses.append(f"SUBSTR(swl.modality_type, 1, 2) <> :{key}")
    return "AND " + " AND ".join(clauses), params


def build_executing_units_sql() -> tuple[str, dict]:
    return EXECUTING_UNITS_SQL, {}


def build_monthly_snapshot_sql(excluded: set[str]) -> tuple[str, dict]:
    mod_filt, mod_params = build_modality_filter(excluded)
    sql = MONTHLY_SNAPSHOT_SQL.format(modality_filter=mod_filt)
    return sql, mod_params


def build_shift_production_sql(excluded: set[str]) -> tuple[str, dict]:
    mod_filt, mod_params = build_modality_filter(excluded)
    sql = SHIFT_PRODUCTION_SQL.format(modality_filter=mod_filt)
    return sql, mod_params
