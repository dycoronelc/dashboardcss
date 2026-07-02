#!/usr/bin/env bash
# ETL nocturno completo — Linux (Debian). Uso en cron:
# 0 2 * * * /opt/apps/dashboard/scripts/run-etl-nightly.sh >> /opt/apps/dashboard/logs/cron-etl.log 2>&1
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="${ROOT}/backend"
VENV="${BACKEND}/.venv/bin/python"

if [[ ! -x "${VENV}" ]]; then
  echo "No se encontró ${VENV}. Ajuste la ruta del virtualenv." >&2
  exit 1
fi

cd "${BACKEND}"
exec "${VENV}" -m app.etl.jobs nightly-all "$@"
