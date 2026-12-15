# Manual or scheduled entry: generate report (no browser) then email via Gmail.
$ErrorActionPreference = "Stop"
$GoNoGo = Split-Path $PSScriptRoot -Parent
$Py = Join-Path $GoNoGo ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" }

Set-Location $GoNoGo
& $Py main.py --mode file --no-open-browser
& $Py scripts\daily_status_email.py