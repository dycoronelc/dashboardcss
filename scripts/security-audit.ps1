# Auditoría de dependencias (Fase 8)
$ErrorActionPreference = "Continue"

function Invoke-Pnpm {
    param([string[]]$Args)
    if (Get-Command pnpm -ErrorAction SilentlyContinue) {
        & pnpm @Args
        return
    }
    Write-Host "pnpm no está en PATH; usando npx pnpm@9.15.9 ..." -ForegroundColor Yellow
    npx --yes pnpm@9.15.9 @Args
}

Write-Host "=== Backend (pip-audit) ===" -ForegroundColor Cyan
Push-Location "$PSScriptRoot\..\backend"
if (Test-Path .\.venv\Scripts\Activate.ps1) {
    .\.venv\Scripts\Activate.ps1
}
pip install pip-audit -q 2>$null
pip-audit
Pop-Location

Write-Host "`n=== Frontend (pnpm audit) ===" -ForegroundColor Cyan
Push-Location "$PSScriptRoot\..\frontend"
Invoke-Pnpm -Args @("audit", "--audit-level=high")
Pop-Location

Write-Host "`nListo." -ForegroundColor Green
