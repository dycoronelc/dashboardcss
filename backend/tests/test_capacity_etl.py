"""Pruebas ETL capacidad CSS."""

import re

from app.etl import capacity_queries
from app.etl.capacity_constants import (
    infer_unit_type,
    map_ris_modality_to_norm,
    shifts_for_unit_type,
    shifts_per_day_for,
)
from app.etl.capacity_transformers import normalize_shift_label


def test_executing_units_sql_has_no_literal_modality_filters():
    sql, params = capacity_queries.build_executing_units_sql()
    assert params == {}
    assert "cod_ejecutora" in sql
    assert "Policlínica de San Antonio" in sql


def test_monthly_snapshot_sql_uses_bind_params():
    sql, params = capacity_queries.build_monthly_snapshot_sql({"IO"})
    assert ":excl0" in sql
    assert params == {"excl0": "IO"}
    assert "active_equipment_count" in sql


def test_shift_production_sql_uses_bind_params():
    sql, params = capacity_queries.build_shift_production_sql({"IO", "PX"})
    assert ":excl0" in sql
    assert ":excl1" in sql
    assert "shift_label" in sql


def test_rfm_radiologist_sql_uses_approved_reports():
    from app.etl.informe_sql import RFM_RADIOLOGIST_SQL

    assert "approved_date" in RFM_RADIOLOGIST_SQL
    assert "radiologist_name" in RFM_RADIOLOGIST_SQL
    assert "study_count" in RFM_RADIOLOGIST_SQL


def test_normalize_shift_label_morning_afternoon_night():
    assert normalize_shift_label("Mañana 7-15") == "MORNING"
    assert normalize_shift_label("Tarde 15-23") == "AFTERNOON"
    assert normalize_shift_label("Noche 23-7") == "NIGHT"


def test_map_ris_modality_to_norm():
    assert map_ris_modality_to_norm("Mamografía") == "MAMOGRAFIA"
    assert map_ris_modality_to_norm("Radiología Convencional", "CR") == "RX_RUTINA"
    assert map_ris_modality_to_norm("Desconocido") == "GENERICO"


def test_infer_unit_type_and_shifts():
    assert infer_unit_type("ULAPS Portobelo", 4560) == "ULAPS"
    assert shifts_for_unit_type("ULAPS") == ["MORNING"]
    assert infer_unit_type("CENEIMA", 4841) == "HOSPITAL"
    assert shifts_for_unit_type("HOSPITAL") == ["MORNING", "AFTERNOON", "NIGHT"]


def test_shifts_per_day_high_complexity_hospital():
    # Alta complejidad en hospital = 2 jornadas.
    assert shifts_per_day_for("RM", "HOSPITAL") == 2
    assert shifts_per_day_for("TC_CORPORAL", "HOSPITAL") == 2
    assert shifts_per_day_for("HEMODINAMIA", "HOSPITAL") == 2


def test_shifts_per_day_standard_or_non_hospital():
    # Modalidad estándar o unidad no hospitalaria = 1 jornada.
    assert shifts_per_day_for("RX_RUTINA", "HOSPITAL") == 1
    assert shifts_per_day_for("US_GENERAL", "HOSPITAL") == 1
    assert shifts_per_day_for("RM", "POLICLINICA") == 1
    assert shifts_per_day_for("TC_CORPORAL", "ULAPS") == 1
