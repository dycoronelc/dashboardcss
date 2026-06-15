"""Mensajes ETL expuestos al cliente (sin detalle técnico)."""

from __future__ import annotations

ETL_PUBLIC_ERROR_MESSAGE = (
    "Ocurrió un error al ejecutar el proceso ETL. Por favor, contacte a soporte."
)


def public_etl_error_message(status: str, error_message: str | None) -> str | None:
    """Oculta DPY-*, stack traces y otros detalles almacenados en BD."""
    if not error_message:
        return None
    if status.upper() in {"FAILED", "ERROR"}:
        return ETL_PUBLIC_ERROR_MESSAGE
    return None
