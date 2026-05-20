from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import oracledb
import structlog

from app.core.config import Settings, get_settings

logger = structlog.get_logger()


class OracleClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._validate_config()

    def _validate_config(self) -> None:
        missing = [
            name
            for name, value in (
                ("ORACLE_HOST", self.settings.oracle_host),
                ("ORACLE_SERVICE_NAME", self.settings.oracle_service_name),
                ("ORACLE_USER", self.settings.oracle_user),
                ("ORACLE_PASSWORD", self.settings.oracle_password),
            )
            if not value
        ]
        if missing:
            raise ValueError(f"Faltan variables de entorno Oracle: {', '.join(missing)}")

    @contextmanager
    def connect(self) -> Iterator[oracledb.Connection]:
        conn = oracledb.connect(
            user=self.settings.oracle_user,
            password=self.settings.oracle_password,
            dsn=self.settings.oracle_dsn,
        )
        try:
            yield conn
        finally:
            conn.close()

    def fetch_all(
        self,
        sql: str,
        params: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        params = params or {}
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                columns = [col[0].lower() for col in cur.description]
                rows = cur.fetchall()
        return [dict(zip(columns, row, strict=True)) for row in rows]

    def ping(self) -> bool:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM DUAL")
                row = cur.fetchone()
        return row is not None and row[0] == 1
