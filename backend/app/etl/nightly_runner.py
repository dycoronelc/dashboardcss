"""Orquestación ETL nocturno: lock, pasos encadenados y códigos de salida."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import structlog

from app.core.config import Settings, get_settings
from app.etl.capacity_pipeline import (
    CapacityEtlResult,
    run_capacity_etl_job,
    run_monthly_capacity_snapshot,
)
from app.core.database import SessionLocal
from app.etl.informe_pipeline import InformeEtlResult, run_informe_all
from app.etl.windows import EtlWindow, iter_months, window_from_months

logger = structlog.get_logger()

EXIT_SUCCESS = 0
EXIT_PARTIAL = 2
EXIT_FAILURE = 1
EXIT_ALREADY_RUNNING = 3


@dataclass
class NightlyStepResult:
    name: str
    status: str
    detail: str
    run_id: str | None = None


@dataclass
class NightlyRunReport:
    started_at: datetime
    finished_at: datetime | None = None
    steps: list[NightlyStepResult] = field(default_factory=list)
    exit_code: int = EXIT_SUCCESS

    @property
    def failed_steps(self) -> list[NightlyStepResult]:
        return [s for s in self.steps if s.status == "FAILED"]

    @property
    def partial_steps(self) -> list[NightlyStepResult]:
        return [s for s in self.steps if s.status == "PARTIAL"]


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def resolve_lock_path(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    raw = (settings.etl_lock_path or "").strip()
    if raw:
        return Path(raw)
    return _backend_root() / "tmp" / "etl.nightly.lock"


def resolve_log_dir(settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    raw = (settings.etl_log_dir or "").strip()
    if raw:
        return Path(raw)
    return _backend_root() / "logs"


def should_run_sync_ue(today: date | None = None, settings: Settings | None = None) -> bool:
    """sync-ue semanal; -1 en config = cada noche."""
    settings = settings or get_settings()
    weekday = settings.etl_sync_ue_weekday
    if weekday < 0:
        return True
    tz = ZoneInfo(settings.etl_timezone)
    ref = today or datetime.now(tz).date()
    return ref.weekday() == weekday


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


@contextmanager
def etl_run_lock(lock_path: Path):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    if lock_path.exists():
        try:
            raw = lock_path.read_text(encoding="utf-8").strip()
            existing_pid = int(raw.split()[0]) if raw else 0
        except (OSError, ValueError):
            existing_pid = 0
        if existing_pid and _pid_alive(existing_pid):
            raise RuntimeError(
                f"ETL nocturno ya en ejecución (PID {existing_pid}). Lock: {lock_path}"
            )
        lock_path.unlink(missing_ok=True)

    lock_path.write_text(f"{os.getpid()} {datetime.now(UTC).isoformat()}\n", encoding="utf-8")
    try:
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def _append_log(log_file: Path | None, line: str) -> None:
    if log_file is None:
        return
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(line)
        if not line.endswith("\n"):
            handle.write("\n")


def _step_from_informe(steps: list[InformeEtlResult]) -> NightlyStepResult:
    failed = [s for s in steps if s.status != "SUCCESS"]
    status = "SUCCESS" if not failed else "FAILED"
    rows = sum(s.rows_processed for s in steps)
    detail = f"filas={rows}, jobs={len(steps)}"
    if failed:
        detail += f" | fallos: {', '.join(s.job for s in failed)}"
    run_id = steps[0].run_id if steps else None
    return NightlyStepResult("informe-all", status, detail, run_id)


def _step_from_capacity(result: CapacityEtlResult) -> NightlyStepResult:
    detail = f"filas={result.rows_processed}"
    if result.message:
        detail += f" | {result.message}"
    return NightlyStepResult(result.job, result.status, detail, result.run_id)


def run_nightly_all(
    *,
    lookback_days: int | None = None,
    reference_date: date | None = None,
    include_sync_ue: bool | None = None,
    continue_on_error: bool = False,
    log_to_file: bool = True,
    settings: Settings | None = None,
) -> NightlyRunReport:
    settings = settings or get_settings()
    tz = ZoneInfo(settings.etl_timezone)
    started = datetime.now(tz)
    report = NightlyRunReport(started_at=started)

    log_file: Path | None = None
    if log_to_file:
        log_dir = resolve_log_dir(settings)
        stamp = started.strftime("%Y%m%d")
        log_file = log_dir / f"etl-nightly-{stamp}.log"

    def log_line(message: str) -> None:
        logger.info("nightly_all", message=message)
        _append_log(log_file, f"[{datetime.now(tz).isoformat()}] {message}")

    steps_plan: list[tuple[str, Callable[[], NightlyStepResult]]] = []

    def run_informe_step() -> NightlyStepResult:
        steps = run_informe_all(lookback_days=lookback_days)
        return _step_from_informe(steps)

    def run_shift_step() -> NightlyStepResult:
        result = run_capacity_etl_job("shift-production", lookback_days=lookback_days)
        return _step_from_capacity(result)

    def run_snapshot_step() -> NightlyStepResult:
        result = run_capacity_etl_job(
            "monthly-snapshot",
            reference_date=reference_date,
        )
        return _step_from_capacity(result)

    def run_sync_ue_step() -> NightlyStepResult:
        result = run_capacity_etl_job("sync-ue")
        return _step_from_capacity(result)

    steps_plan.append(("informe-all", run_informe_step))
    steps_plan.append(("shift-production", run_shift_step))
    steps_plan.append(("monthly-snapshot", run_snapshot_step))

    run_sync = include_sync_ue if include_sync_ue is not None else should_run_sync_ue(settings=settings)
    if run_sync:
        steps_plan.append(("sync-ue", run_sync_ue_step))

    log_line(
        f"Inicio ETL nocturno — pasos: {[n for n, _ in steps_plan]}, "
        f"lookback_days={lookback_days or settings.etl_lookback_days}"
    )

    exit_code = EXIT_SUCCESS
    for name, runner in steps_plan:
        log_line(f"→ Iniciando {name}")
        try:
            step = runner()
        except Exception as exc:  # noqa: BLE001
            step = NightlyStepResult(name, "FAILED", str(exc)[:500])
        report.steps.append(step)
        log_line(f"← {step.name} {step.status}: {step.detail}")

        if step.status == "FAILED":
            exit_code = EXIT_FAILURE
            if not continue_on_error:
                log_line(f"Detenido tras fallo en {step.name}")
                break
        elif step.status == "PARTIAL" and exit_code == EXIT_SUCCESS:
            exit_code = EXIT_PARTIAL

    report.finished_at = datetime.now(tz)
    report.exit_code = exit_code
    log_line(f"Fin ETL nocturno — exit_code={exit_code}")
    return report


def run_nightly_all_with_lock(
    *,
    lookback_days: int | None = None,
    reference_date: date | None = None,
    include_sync_ue: bool | None = None,
    continue_on_error: bool = False,
    log_to_file: bool = True,
    settings: Settings | None = None,
) -> NightlyRunReport:
    settings = settings or get_settings()
    lock_path = resolve_lock_path(settings)
    try:
        with etl_run_lock(lock_path):
            return run_nightly_all(
                lookback_days=lookback_days,
                reference_date=reference_date,
                include_sync_ue=include_sync_ue,
                continue_on_error=continue_on_error,
                log_to_file=log_to_file,
                settings=settings,
            )
    except RuntimeError as exc:
        if "ya en ejecución" in str(exc):
            report = NightlyRunReport(
                started_at=datetime.now(UTC),
                finished_at=datetime.now(UTC),
                exit_code=EXIT_ALREADY_RUNNING,
            )
            report.steps.append(NightlyStepResult("lock", "FAILED", str(exc)))
            return report
        raise


def run_backfill(
    start_month: date,
    end_month: date,
    *,
    include_sync_ue: bool = True,
    continue_on_error: bool = True,
    log_to_file: bool = True,
    settings: Settings | None = None,
) -> NightlyRunReport:
    """Carga histórica por rango de meses [start_month, end_month].

    - informe-all y shift-production reconstruyen todo el rango en una sola pasada
      (el SQL agrega por mes, así que es idempotente y borra/inserta el rango).
    - monthly-snapshot se ejecuta mes a mes (es un snapshot puntual por mes).
    - RFM se reconstruye mes a mes dentro de informe-all.
    """
    settings = settings or get_settings()
    tz = ZoneInfo(settings.etl_timezone)
    started = datetime.now(tz)
    report = NightlyRunReport(started_at=started)

    window: EtlWindow = window_from_months(start_month, end_month)

    log_file: Path | None = None
    if log_to_file:
        log_dir = resolve_log_dir(settings)
        stamp = started.strftime("%Y%m%d-%H%M%S")
        log_file = log_dir / f"etl-backfill-{stamp}.log"

    def log_line(message: str) -> None:
        logger.info("backfill", message=message)
        _append_log(log_file, f"[{datetime.now(tz).isoformat()}] {message}")

    log_line(
        f"Inicio backfill - rango {start_month.isoformat()} .. {end_month.isoformat()}"
    )

    exit_code = EXIT_SUCCESS

    def record(step: NightlyStepResult) -> bool:
        nonlocal exit_code
        report.steps.append(step)
        log_line(f"<- {step.name} {step.status}: {step.detail}")
        if step.status == "FAILED":
            exit_code = EXIT_FAILURE
            return continue_on_error
        return True

    if include_sync_ue:
        log_line("-> sync-ue")
        if not record(_step_from_capacity(run_capacity_etl_job("sync-ue"))):
            report.finished_at = datetime.now(tz)
            report.exit_code = exit_code
            return report

    log_line("-> informe-all (rango completo)")
    informe_steps = run_informe_all(window=window)
    if not record(_step_from_informe(informe_steps)) and not continue_on_error:
        report.finished_at = datetime.now(tz)
        report.exit_code = exit_code
        return report

    log_line("-> shift-production (rango completo)")
    shift = run_capacity_etl_job("shift-production", window=window)
    if not record(_step_from_capacity(shift)) and not continue_on_error:
        report.finished_at = datetime.now(tz)
        report.exit_code = exit_code
        return report

    for month in iter_months(start_month, end_month):
        log_line(f"-> monthly-snapshot {month.isoformat()}")
        db = SessionLocal()
        try:
            snap = run_monthly_capacity_snapshot(db, reference_date=month)
        finally:
            db.close()
        step = _step_from_capacity(snap)
        step.name = f"monthly-snapshot {month.strftime('%Y-%m')}"
        if not record(step) and not continue_on_error:
            break

    report.finished_at = datetime.now(tz)
    report.exit_code = exit_code
    log_line(f"Fin backfill - exit_code={exit_code}")
    return report


def format_report(report: NightlyRunReport) -> str:
    lines = [
        f"ETL nocturno finalizado — exit_code={report.exit_code}",
        f"Inicio: {report.started_at.isoformat()}",
        f"Fin: {report.finished_at.isoformat() if report.finished_at else '-'}",
        "Pasos:",
    ]
    for step in report.steps:
        lines.append(f"  - {step.name}: {step.status} ({step.detail})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="ETL nocturno completo (con lock)")
    parser.add_argument("--days", type=int, default=None, help="Ventana móvil en días")
    parser.add_argument("--month", type=str, default=None, help="Mes snapshot YYYY-MM-DD")
    parser.add_argument(
        "--sync-ue",
        action="store_true",
        help="Forzar sync-ue esta noche",
    )
    parser.add_argument(
        "--skip-sync-ue",
        action="store_true",
        help="Omitir sync-ue aunque sea día semanal",
    )
    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="Seguir con los siguientes pasos si uno falla",
    )
    parser.add_argument(
        "--no-log-file",
        action="store_true",
        help="No escribir logs/etl-nightly-YYYYMMDD.log",
    )
    args = parser.parse_args(argv)

    ref = date.fromisoformat(args.month) if args.month else None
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
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
