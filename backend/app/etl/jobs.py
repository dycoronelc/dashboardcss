"""CLI: python -m app.etl.jobs nightly [--days N]"""

from __future__ import annotations

import argparse
import sys

import structlog

from app.etl.pipeline import run_etl_job

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
)
logger = structlog.get_logger()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ETL Radiología Pacífica Salud")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("nightly", help="Ejecutar carga incremental (ventana móvil)")
    run_parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="Días hacia atrás (default: ETL_LOOKBACK_DAYS del .env)",
    )

    ping_parser = sub.add_parser("ping-oracle", help="Probar conexión a Oracle")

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

    if args.command == "nightly":
        logger.info("etl_start", lookback_days=args.days)
        result = run_etl_job(lookback_days=args.days)
        print(
            f"ETL {result.status}: extraídos={result.extracted_count}, "
            f"cargados={result.inserted_count}, omitidos={result.skipped_count}, "
            f"agregados={result.aggregate_rows}, run_id={result.run_id}"
        )
        if result.message:
            print(f"Error: {result.message}", file=sys.stderr)
        return 0 if result.status in ("SUCCESS", "PARTIAL") else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
