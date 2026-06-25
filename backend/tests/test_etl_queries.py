"""Pruebas de construcción segura de consultas Oracle ETL."""

import re

import pytest

from app.etl import queries

_BIND_PLACEHOLDER = re.compile(r":(?:pc\d+|excl\d+|window_start|window_end)")


def test_studies_sql_uses_bind_params_not_literal_values():
    sql, params = queries.build_studies_sql(
        excluded={"IO", "PX"},
        reporting_view="VWREPORTINGTIME2",
        patient_class_keys=[1, 2],
    )

    assert "IO" not in sql
    assert "PX" not in sql
    assert "'1'" not in sql
    assert ":pc0" in sql
    assert ":pc1" in sql
    assert ":excl0" in sql
    assert ":excl1" in sql
    assert params == {"pc0": 1, "pc1": 2, "excl0": "IO", "excl1": "PX"}
    assert _BIND_PLACEHOLDER.search(sql)


def test_radiologists_sql_returns_filter_bind_params():
    sql, params = queries.build_radiologists_sql(excluded={"IO"}, patient_class_keys=[5])

    assert ":pc0" in sql
    assert ":excl0" in sql
    assert params == {"pc0": 5, "excl0": "IO"}
    assert "5" not in sql.replace(":pc0", "")


def test_technologists_sql_empty_filters_returns_no_extra_params():
    sql, params = queries.build_technologists_sql(excluded=set(), patient_class_keys=None)

    assert params == {}
    assert "patient_class_key IN" not in sql
    assert "modality_type" not in sql or "<>" not in sql


def test_modality_filter_rejects_invalid_code():
    with pytest.raises(ValueError, match="modalidad no válido"):
        queries.build_modality_filter({"IO'; DROP TABLE site_worklist; --"})


def test_patient_class_filter_rejects_invalid_key():
    with pytest.raises(ValueError, match="patient_class_key no válido"):
        queries.build_patient_class_filter([-1])
