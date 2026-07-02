"""Pruebas de las fórmulas de capacidad (base mensual)."""

from datetime import date

from app.capacity.service import (
    _scale,
    _working_days_in_month,
    _working_days_in_range,
)


def test_working_days_in_month_june_2025():
    # Junio 2025: 30 días, 4 fines de semana completos -> 21 hábiles.
    assert _working_days_in_month(2025, 6) == 21


def test_working_days_in_month_february_2024_leap():
    # Febrero 2024 (bisiesto): 29 días -> 21 hábiles.
    assert _working_days_in_month(2024, 2) == 21


def test_working_days_in_range_sums_each_month():
    total = _working_days_in_range(date(2025, 1, 1), date(2025, 3, 1))
    expected = (
        _working_days_in_month(2025, 1)
        + _working_days_in_month(2025, 2)
        + _working_days_in_month(2025, 3)
    )
    assert total == expected


def test_working_days_in_range_single_month():
    assert _working_days_in_range(date(2025, 6, 1), date(2025, 6, 1)) == 21


def test_scale_neutral_without_adjustment():
    assert _scale(100, 100) == 1.0


def test_scale_proportional_increase():
    assert _scale(100, 105) == 1.05


def test_scale_zero_base_is_neutral():
    # Sin base de recursos no se puede escalar; el ajuste se ignora.
    assert _scale(0, 5) == 1.0
