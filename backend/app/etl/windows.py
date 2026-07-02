"""Utilidades de ventana temporal para el ETL (granularidad mensual)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.config import Settings


def add_month(month_start: date) -> date:
    """Devuelve el primer día del mes siguiente."""
    if month_start.month == 12:
        return month_start.replace(year=month_start.year + 1, month=1)
    return month_start.replace(month=month_start.month + 1)


def month_end_date(month_start: date) -> date:
    """Último día del mes indicado."""
    return add_month(month_start) - timedelta(days=1)


def iter_months(start_month: date, end_month: date) -> Iterator[date]:
    """Itera el primer día de cada mes en el rango [start_month, end_month]."""
    current = start_month.replace(day=1)
    last = end_month.replace(day=1)
    while current <= last:
        yield current
        current = add_month(current)


@dataclass(frozen=True)
class EtlWindow:
    """Ventana de extracción y rango de meses a reconstruir en Postgres."""

    window_start: datetime
    window_end: datetime
    start_month: date
    end_month: date


def window_from_months(start_month: date, end_month: date) -> EtlWindow:
    start = start_month.replace(day=1)
    end = end_month.replace(day=1)
    return EtlWindow(
        window_start=datetime.combine(start, datetime.min.time()),
        window_end=datetime.combine(add_month(end), datetime.min.time()),
        start_month=start,
        end_month=end,
    )


def window_from_lookback(lookback_days: int | None, settings: Settings) -> EtlWindow:
    days = lookback_days if lookback_days is not None else settings.etl_lookback_days
    tz = ZoneInfo(settings.etl_timezone)
    today = datetime.now(tz).date()
    start_month = (today - timedelta(days=days)).replace(day=1)
    end_month = today.replace(day=1)
    return window_from_months(start_month, end_month)
