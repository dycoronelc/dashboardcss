# ETL nocturno completo — Windows (Task Scheduler o ejecución manual)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Backend = Join-Path $Root "backend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Error "No se encontró $Python"
}

Set-Location $Backend
& $Python -m app.etl.jobs nightly-all @args
exit $LASTEXITCODE
