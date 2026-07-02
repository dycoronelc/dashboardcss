"""CLI ETL — capacidad + informe CSS."""

from __future__ import annotations

import argparse
import sys
from datetime import date

import structlog

# La consola de Windows suele usar cp1252 y falla con caracteres UTF-8
# (flechas, guiones largos, tildes en logs). Forzamos UTF-8 en la salida.
for _stream in (sys.stdout, sys.stderr):
    reconfigure = getattr(_stream, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass

from app.etl.capacity_pipeline import run_capacity_etl_job
from app.etl.informe_pipeline import run_informe_all, run_informe_etl_job
from app.etl.nightly_runner import (
    EXIT_ALREADY_RUNNING,
    format_report,
    run_backfill,
    run_nightly_all_with_lock,
)

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
)
logger = structlog.get_logger()


def _parse_reference_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _parse_month(value: str) -> date:
    """Acepta 'YYYY-MM' o 'YYYY-MM-DD' y devuelve el primer día del mes."""
    parts = value.split("-")
    if len(parts) < 2:
        raise ValueError(f"Mes inválido: {value!r}. Use formato YYYY-MM.")
    return date(int(parts[0]), int(parts[1]), 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ETL Imaginología CSS")
    sub = parser.add_subparsers(dest="command", required=True)

    informe_parser = sub.add_parser("informe-all", help="Carga agregados del informe (6 secciones)")
    informe_parser.add_argument("--days", type=int, default=None)

    for job in (
        "productividad-puntos",
        "tiempos-mamas",
        "rfm",
        "lunit-mamas",
        "lunit-chest",
    ):
        p = sub.add_parser(job, help=f"ETL sección {job}")
        p.add_argument("--days", type=int, default=None)

    sub.add_parser("ping-oracle", help="Probar conexión a Oracle")
    sub.add_parser("sync-ue", help="Sincronizar catálogo de Unidades Ejecutoras desde Oracle")

    snap_parser = sub.add_parser(
        "monthly-snapshot",
        help="Snapshot mensual de equipos/técnicos/radiólogos activos por UE",
    )
    snap_parser.add_argument("--month", type=str, default=None)

    shift_parser = sub.add_parser(
        "shift-production",
        help="Agregados diarios de producción por UE, turno y modalidad",
    )
    shift_parser.add_argument("--days", type=int, default=None)

    capacity_all = sub.add_parser(
        "capacity-all",
        help="Ejecutar sync-ue, monthly-snapshot y shift-production",
    )
    capacity_all.add_argument("--days", type=int, default=None)
    capacity_all.add_argument("--month", type=str, default=None)

    backfill_parser = sub.add_parser(
        "backfill",
        help="Carga histórica por rango de meses (informe + capacidad)",
    )
    backfill_parser.add_argument(
        "--from", dest="month_from", type=str, required=True, help="Mes inicial YYYY-MM"
    )
    backfill_parser.add_argument(
        "--to", dest="month_to", type=str, required=True, help="Mes final YYYY-MM"
    )
    backfill_parser.add_argument("--skip-sync-ue", action="store_true")
    backfill_parser.add_argument("--stop-on-error", action="store_true")
    backfill_parser.add_argument("--no-log-file", action="store_true")

    nightly_all = sub.add_parser(
        "nightly-all",
        help="Job nocturno completo: informe + capacidad (con lock y log)",
    )
    nightly_all.add_argument("--days", type=int, default=None)
    nightly_all.add_argument("--month", type=str, default=None)
    nightly_all.add_argument("--sync-ue", action="store_true")
    nightly_all.add_argument("--skip-sync-ue", action="store_true")
    nightly_all.add_argument("--continue-on-error", action="store_true")
    nightly_all.add_argument("--no-log-file", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "ping-oracle":
        from app.etl.oracle_client import OracleClient

        client = OracleClient()
        ok = client.ping()
        if ok:
            print("Conexión Oracle OK.")
            return 0
        print("Conexión Oracle falló.", file=sys.stderr)
        return 1

    if args.command == "informe-all":
        steps = run_informe_all(lookback_days=args.days)
        failed = [s for s in steps if s.status != "SUCCESS"]
        for step in steps:
            print(f"  {step.job}: {step.status} ({step.rows_processed} filas)")
        return 1 if failed else 0

    if args.command in (
        "productividad-puntos",
        "tiempos-mamas",
        "rfm",
        "lunit-mamas",
        "lunit-chest",
    ):
        result = run_informe_etl_job(args.command, lookback_days=args.days)
        print(f"Job {result.job} {result.status}: filas={result.rows_processed}")
        if result.message:
            print(f"Error: {result.message}", file=sys.stderr)
        return 0 if result.status == "SUCCESS" else 1

    if args.command in ("sync-ue", "monthly-snapshot", "shift-production"):
        ref = _parse_reference_date(getattr(args, "month", None))
        result = run_capacity_etl_job(
            args.command,
            lookback_days=getattr(args, "days", None),
            reference_date=ref,
        )
        print(f"Job {result.job} {result.status}: filas={result.rows_processed}")
        if result.message:
            print(f"Error: {result.message}", file=sys.stderr)
        return 0 if result.status == "SUCCESS" else 1

    if args.command == "capacity-all":
        ref = _parse_reference_date(args.month)
        steps = [
            run_capacity_etl_job("sync-ue"),
            run_capacity_etl_job("monthly-snapshot", reference_date=ref),
            run_capacity_etl_job("shift-production", lookback_days=args.days),
        ]
        failed = [s for s in steps if s.status != "SUCCESS"]
        for step in steps:
            print(f"  {step.job}: {step.status} ({step.rows_processed} filas)")
        return 1 if failed else 0

    if args.command == "backfill":
        try:
            month_from = _parse_month(args.month_from)
            month_to = _parse_month(args.month_to)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        if month_from > month_to:
            print("Error: --from no puede ser posterior a --to.", file=sys.stderr)
            return 1

        report = run_backfill(
            month_from,
            month_to,
            include_sync_ue=not args.skip_sync_ue,
            continue_on_error=not args.stop_on_error,
            log_to_file=not args.no_log_file,
        )
        print(format_report(report))
        return report.exit_code

    if args.command == "nightly-all":
        ref = _parse_reference_date(args.month)
        include_sync: bool | None = None
        if args.sync_ue:
            include_sync = True
        elif args.skip_sync_ue:
            include_sync = False

        report = run_nightly_all_with_lock(
            lookback_days=args.days,
            reference_date=ref,
            include_sync_ue=include_sync,
            continue_on_error=args.continue_on_error,
            log_to_file=not args.no_log_file,
        )
        print(format_report(report))
        if report.exit_code == EXIT_ALREADY_RUNNING:
            print("Otra instancia del ETL ya está en ejecución.", file=sys.stderr)
        return report.exit_code

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
