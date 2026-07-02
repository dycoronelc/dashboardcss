"""Catálogo de modalidades normativas CSS (NO-DENSYPS-02) y mapeo RIS → norma."""

from __future__ import annotations

from dataclasses import dataclass

CAPACITY_STANDARD_FACTOR = 0.80
SHIFT_HOURS = 8


@dataclass(frozen=True)
class NormModalitySeed:
    norm_code: str
    norm_name: str
    equipment_studies_per_hour: float
    physician_studies_per_hour: float
    technologist_studies_per_hour: float
    physician_points_per_hour: float
    technologist_points_per_hour: float


NORM_MODALITY_SEEDS: tuple[NormModalitySeed, ...] = (
    NormModalitySeed(
        "RX_RUTINA",
        "Radiología rutina",
        8.5,
        12.5,
        8.5,
        12.5,
        9.0,
    ),
    NormModalitySeed(
        "RX_CONTRASTADA",
        "Radiología contrastada",
        3.0,
        5.0,
        3.0,
        50.0,
        30.0,
    ),
    NormModalitySeed(
        "FLUOROSCOPIA",
        "Fluoroscopía",
        1.75,
        1.75,
        1.75,
        17.0,
        17.0,
    ),
    NormModalitySeed(
        "US_GENERAL",
        "Ultrasonido general",
        3.0,
        3.0,
        3.0,
        15.0,
        18.0,
    ),
    NormModalitySeed(
        "US_VASCULAR",
        "Ultrasonido vascular",
        1.5,
        1.25,
        1.5,
        15.0,
        17.0,
    ),
    NormModalitySeed(
        "MAMOGRAFIA",
        "Mamografía",
        2.88,
        3.5,
        2.88,
        21.0,
        17.0,
    ),
    NormModalitySeed(
        "TC_NEURO",
        "Tomografía neuroimagen",
        4.0,
        4.0,
        3.0,
        25.0,
        20.0,
    ),
    NormModalitySeed(
        "TC_CORPORAL",
        "Tomografía imagen corporal",
        3.0,
        2.6,
        3.0,
        25.0,
        25.0,
    ),
    NormModalitySeed(
        "RM",
        "Resonancia magnética",
        1.5,
        2.5,
        2.5,
        25.0,
        25.0,
    ),
    NormModalitySeed(
        "MEDICINA_NUCLEAR",
        "Medicina nuclear",
        2.66,
        7.0,
        2.66,
        60.0,
        25.0,
    ),
    NormModalitySeed(
        "HEMODINAMIA",
        "Hemodinámica",
        1.0,
        1.0,
        1.0,
        10.0,
        10.0,
    ),
    NormModalitySeed(
        "RX_VASCULAR_INTERV",
        "Radiología vascular e intervencionista",
        1.0,
        1.25,
        1.0,
        20.0,
        20.0,
    ),
    NormModalitySeed(
        "DENSITOMETRIA",
        "Densitometría ósea",
        3.0,
        12.0,
        8.0,
        24.0,
        16.0,
    ),
    NormModalitySeed(
        "GENERICO",
        "Genérico / sin clasificar",
        3.0,
        3.0,
        3.0,
        15.0,
        15.0,
    ),
)

# Patrones (uppercase) sobre modality_name RIS → norm_code
RIS_MODALITY_TO_NORM: tuple[tuple[str, str], ...] = (
    ("MAMOGRAF", "MAMOGRAFIA"),
    ("TOMOGRAF", "TC_CORPORAL"),
    ("TC ", "TC_CORPORAL"),
    ("TAC", "TC_CORPORAL"),
    ("NEURO", "TC_NEURO"),
    ("CRANEO", "TC_NEURO"),
    ("CEREBRO", "TC_NEURO"),
    ("RESONANCIA", "RM"),
    ("RM ", "RM"),
    ("ULTRASON", "US_GENERAL"),
    ("ECOGRAF", "US_GENERAL"),
    ("DOPPLER", "US_VASCULAR"),
    ("VASCULAR", "US_VASCULAR"),
    ("MEDICINA NUCLEAR", "MEDICINA_NUCLEAR"),
    ("NUCLEAR", "MEDICINA_NUCLEAR"),
    ("DENSITOMET", "DENSITOMETRIA"),
    ("DEXA", "DENSITOMETRIA"),
    ("FLUOROS", "FLUOROSCOPIA"),
    ("CONTRAST", "RX_CONTRASTADA"),
    ("INTERVENC", "RX_VASCULAR_INTERV"),
    ("HEMODIN", "HEMODINAMIA"),
    ("ANGIO", "HEMODINAMIA"),
    ("RADIOLOG", "RX_RUTINA"),
    ("RAYOS", "RX_RUTINA"),
    ("CONVENCIONAL", "RX_RUTINA"),
)


def map_ris_modality_to_norm(modality_name: str | None, modality_code: str | None = None) -> str:
    """Resuelve categoría normativa a partir del nombre/código RIS."""
    parts: list[str] = []
    if modality_name:
        parts.append(modality_name.upper())
    if modality_code:
        parts.append(modality_code.upper())
    haystack = " ".join(parts)
    for needle, norm_code in RIS_MODALITY_TO_NORM:
        if needle in haystack:
            return norm_code
    return "GENERICO"


def infer_unit_type(ue_name: str, source_org_key: int) -> str:
    """Hospital vs policlínica/ULAPS según nombre y claves conocidas."""
    upper = ue_name.upper()
    if "ULAPS" in upper:
        return "ULAPS"
    if "POLICLIN" in upper or "POLICLÍN" in upper:
        return "POLICLINICA"
    hospital_keys = {4740, 4841, 5480, 3752, 4160}
    hospital_names = ("HOSPITAL", "CENEIMA", "CARDIOTOR", "CARDIOTÓR", "INSTITUTO")
    if source_org_key in hospital_keys or any(n in upper for n in hospital_names):
        return "HOSPITAL"
    return "POLICLINICA"


def shifts_for_unit_type(unit_type: str) -> list[str]:
    if unit_type == "HOSPITAL":
        return ["MORNING", "AFTERNOON", "NIGHT"]
    return ["MORNING"]


# Modalidades de alta complejidad cuyo equipo opera en turno extendido
# (segunda jornada) en hospitales/centros especializados. RM, TC y
# angiografía/hemodinamia son equipos caros que no se apagan tras 8h.
HIGH_COMPLEXITY_NORMS: frozenset[str] = frozenset(
    {"RM", "TC_NEURO", "TC_CORPORAL", "HEMODINAMIA", "RX_VASCULAR_INTERV"}
)


def shifts_per_day_for(norm_code: str, unit_type: str) -> int:
    """Jornadas de 8h por día hábil efectivas según norma y tipo de unidad.

    La norma base es una jornada de 8h. Los equipos de alta complejidad
    operan una segunda jornada en hospitales, por lo que su capacidad
    instalada se calcula sobre 2 jornadas.
    """
    if norm_code in HIGH_COMPLEXITY_NORMS and unit_type == "HOSPITAL":
        return 2
    return 1
