# Start lab services, scanner and agent (Windows). Usage: powershell -File scripts/run_all.ps1
# Loads .env into the process env (lab services don't read .env themselves), then launches each service hidden.
# Stop with: powershell -File scripts/stop_all.ps1
param([switch]$Scripted)  # -Scripted: no LLM (DEMO_SCRIPTED=1, replays demo/script.json)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
Get-Content .env | ForEach-Object {
    $l = ($_ -split " #")[0].Trim()
    if ($l -and -not $l.StartsWith("#") -and $l.Contains("=")) {
        $k, $v = $l -split "=", 2
        [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), "Process")
    }
}
if ($Scripted) { [Environment]::SetEnvironmentVariable("DEMO_SCRIPTED", "1", "Process") }
$py = ".venv\Scripts\python.exe"
& $py scripts/export_lab_config.py
New-Item -ItemType Directory -Force logs | Out-Null
$svc = @(
    @("services.freezer.main:app_factory", 8101), @("services.scheduler.main:app_factory", 8102),
    @("services.courier.main:app_factory", 8103), @("services.station.main:app_factory", 8104),
    @("services.scanner.main:app_factory", 8105), @("agent.main:create_app", 8000))
foreach ($s in $svc) {
    $name = ($s[0] -split "[.:]")[1]; if ($s[0] -like "agent*") { $name = "agent" }
    Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList "-m", "uvicorn", "--factory", $s[0], "--port", $s[1] `
        -RedirectStandardOutput "logs\$name.out.log" -RedirectStandardError "logs\$name.err.log"
}
Write-Host "started 6 services (logs in logs\). Dashboard: cd dashboard; npm run dev"
