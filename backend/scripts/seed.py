"""Datos iniciales: modalidades, reglas SLA y usuario administrador."""

from __future__ import annotations

import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.analytics import DimModality, SlaRule
from app.models.auth import User

MODALITIES = [
    ("CR", "Rayos X / CR"),
    ("DX", "Rayos X / DX"),
    ("CT", "Tomografía (CT)"),
    ("MR", "Resonancia (MR)"),
    ("US", "Ultrasonido"),
    ("MG", "Mamografía"),
    ("NM", "Medicina nuclear"),
    ("XA", "Angiografía"),
    ("RF", "Fluoroscopía"),
]

# SLA en minutos según documentación (valores iniciales hasta validación hospital)
SLA_BY_MODALITY_CODE: dict[str, int] = {
    "CR": 24 * 60,
    "DX": 24 * 60,
    "CT": 48 * 60,
    "MR": 48 * 60,
    "US": 48 * 60,
    "MG": 48 * 60,
    "NM": 48 * 60,
    "XA": 48 * 60,
    "RF": 48 * 60,
}


def seed_modalities(db) -> dict[str, int]:
    code_to_id: dict[str, int] = {}
    for code, name in MODALITIES:
        existing = db.scalar(select(DimModality).where(DimModality.modality_code == code))
        if existing:
            code_to_id[code] = existing.modality_id
            continue
        row = DimModality(modality_code=code, modality_name=name)
        db.add(row)
        db.flush()
        code_to_id[code] = row.modality_id
    return code_to_id


def seed_sla_rules(db, modality_ids: dict[str, int]) -> None:
    for code, minutes in SLA_BY_MODALITY_CODE.items():
        modality_id = modality_ids.get(code)
        if modality_id is None:
            continue
        exists = db.scalar(
            select(SlaRule).where(
                SlaRule.modality_id == modality_id,
                SlaRule.patient_class_id.is_(None),
            )
        )
        if exists:
            continue
        db.add(SlaRule(modality_id=modality_id, patient_class_id=None, sla_minutes=minutes))


def seed_admin_user(db) -> None:
    settings = get_settings()
    if not settings.seed_admin_email.strip() or not settings.seed_admin_password:
        raise ValueError(
            "Defina SEED_ADMIN_EMAIL y SEED_ADMIN_PASSWORD en .env antes de ejecutar el seed."
        )
    existing = db.scalar(select(User).where(User.email == settings.seed_admin_email))
    if existing:
        print(f"Usuario admin ya existe: {settings.seed_admin_email}")
        return

    db.add(
        User(
            email=settings.seed_admin_email,
            full_name=settings.seed_admin_full_name,
            password_hash=hash_password(settings.seed_admin_password),
            role="admin",
            is_active=True,
            must_change_password=True,
        )
    )
    print(f"Usuario admin creado: {settings.seed_admin_email}")
    print("  Debe cambiar la contraseña en el primer inicio de sesión (must_change_password=true).")


def main() -> int:
    settings = get_settings()
    print(f"Seed — {settings.app_name}")

    db = SessionLocal()
    try:
        modality_ids = seed_modalities(db)
        seed_sla_rules(db, modality_ids)
        seed_admin_user(db)
        db.commit()
        print("Seed completado.")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"Error en seed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
