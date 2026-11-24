# Stop the services started by run_all.ps1 (uvicorn processes from this repo's venv).
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "uvicorn" -and $_.CommandLine -match "Custody-OS" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Write-Host "stopped"
