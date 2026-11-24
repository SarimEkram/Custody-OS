param([switch]$Scripted)
# Reset demo state (Windows): stop services, reseed, restart. Usage: powershell -File scripts/reset_demo.ps1
Set-Location (Split-Path $PSScriptRoot -Parent)
& powershell -File scripts/stop_all.ps1
& .venv\Scripts\python.exe -m db.seed --reset
& powershell -File scripts/run_all.ps1 $(if ($Scripted) { '-Scripted' })
