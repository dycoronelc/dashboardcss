"""Normalización de turnos Oracle → códigos internos."""

from __future__ import annotations

import re

_SHIFT_NORMALIZE = re.compile(r"[^A-Z0-9]+")


def normalize_shift_label(raw: str | None) -> str:
    """
    Mapea site_m_tipohorario() a MORNING | AFTERNOON | NIGHT.

    Acepta variantes en español/inglés y rangos horarios.
    """
    if not raw or not str(raw).strip():
        return "UNKNOWN"

    text = str(raw).strip().upper()
    compact = _SHIFT_NORMALIZE.sub("", text)

    if any(k in text for k in ("NOCHE", "NIGHT", "11PM", "23:", "2300", "11-7", "11A7")):
        return "NIGHT"
    if any(k in text for k in ("TARDE", "AFTERNOON", "PM", "15:", "3PM", "15-23", "3-11")):
        return "AFTERNOON"
    if any(k in text for k in ("MAÑANA", "MANANA", "MORNING", "AM", "7AM", "07:", "7-15", "7A3")):
        return "MORNING"

    if "1" in compact and "7" in compact and "3" in compact:
        if compact.index("1") < compact.index("3"):
            return "MORNING"
        return "AFTERNOON"

    return "UNKNOWN"
