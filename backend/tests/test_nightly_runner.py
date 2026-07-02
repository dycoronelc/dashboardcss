"""Pruebas del orquestador ETL nocturno."""

from datetime import date
from unittest.mock import patch

import pytest

from app.etl.informe_pipeline import InformeEtlResult
from app.etl.nightly_runner import (
    EXIT_ALREADY_RUNNING,
    EXIT_FAILURE,
    EXIT_PARTIAL,
    EXIT_SUCCESS,
    etl_run_lock,
    run_nightly_all,
    should_run_sync_ue,
)


def test_should_run_sync_ue_weekly_default_sunday():
    assert should_run_sync_ue(date(2026, 3, 1)) is True
    assert should_run_sync_ue(date(2026, 3, 2)) is False


def test_should_run_sync_ue_every_night(monkeypatch):
    monkeypatch.setenv("ETL_SYNC_UE_WEEKDAY", "-1")
    from app.core.config import get_settings

    get_settings.cache_clear()
    assert should_run_sync_ue(date(2026, 3, 2)) is True
    get_settings.cache_clear()


def test_etl_lock_prevents_second_runner(tmp_path):
    lock_path = tmp_path / "etl.lock"
    with etl_run_lock(lock_path):
        with pytest.raises(RuntimeError, match="ya en ejecución"):
            with etl_run_lock(lock_path):
                pass


def test_run_nightly_all_stops_on_failure():
    with (
        patch("app.etl.nightly_runner.run_informe_all") as mock_informe,
        patch("app.etl.nightly_runner.run_capacity_etl_job") as mock_capacity,
    ):
        mock_informe.return_value = [
            InformeEtlResult("productividad-puntos", "1", "FAILED", 0, "error")
        ]
        report = run_nightly_all(log_to_file=False, include_sync_ue=False)
        assert report.exit_code == EXIT_FAILURE
        assert len(report.steps) == 1
        mock_capacity.assert_not_called()


def test_run_nightly_all_success():
    with (
        patch("app.etl.nightly_runner.run_informe_all") as mock_informe,
        patch("app.etl.nightly_runner.run_capacity_etl_job") as mock_capacity,
    ):
        from app.etl.capacity_pipeline import CapacityEtlResult

        mock_informe.return_value = [
            InformeEtlResult("productividad-puntos", "1", "SUCCESS", 10),
            InformeEtlResult("rfm", "2", "SUCCESS", 5),
        ]
        mock_capacity.side_effect = [
            CapacityEtlResult("shift-production", "3", "SUCCESS", 3),
            CapacityEtlResult("monthly-snapshot", "4", "SUCCESS", 4),
        ]
        report = run_nightly_all(log_to_file=False, include_sync_ue=False)
        assert report.exit_code == EXIT_SUCCESS
        assert [s.name for s in report.steps] == [
            "informe-all",
            "shift-production",
            "monthly-snapshot",
        ]
