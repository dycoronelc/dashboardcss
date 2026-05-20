# Configuración inicial del backend (sin Docker)
# Ejecutar desde la raíz del repositorio: .\scripts\setup-backend.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"

Set-Location $Backend

if (-not (Test-Path ".venv")) {
    Write-Host "Creando entorno virtual Python 3.12..."
    py -3.12 -m venv .venv
}

Write-Host "Activando venv e instalando dependencias..."
& ".\.venv\Scripts\pip.exe" install -e ".[dev]"

if (-not (Test-Path (Join-Path $Root ".env"))) {
    Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root ".env")
    Write-Host "Archivo .env creado desde .env.example — revise DATABASE_URL."
}

Write-Host "Aplicando migraciones..."
& ".\.venv\Scripts\alembic.exe" upgrade head

Write-Host "Ejecutando seed..."
& ".\.venv\Scripts\python.exe" -m scripts.seed

Write-Host ""
Write-Host "Listo. Inicie la API con:"
Write-Host "  cd backend"
Write-Host "  .\.venv\Scripts\Activate.ps1"
Write-Host "  uvicorn app.main:app --reload --port 8000"
