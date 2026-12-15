# Registers a Windows scheduled task: Daily LIT status at 8:00 PM local time.
# Run once in PowerShell (same user that has VPN / .env).

$GoNoGo = Split-Path $PSScriptRoot -Parent
$RunScript = Join-Path $GoNoGo "scripts\run_daily_status.ps1"

$Action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$RunScript`"" `
    -WorkingDirectory $GoNoGo

$Trigger = New-ScheduledTaskTrigger -Daily -At "8:00PM"
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive

Register-ScheduledTask -TaskName "LIT Daily Status (8 PM)" -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Force

Write-Host "Registered task 'LIT Daily Status (8 PM)'. Test: Start-ScheduledTask -TaskName 'LIT Daily Status (8 PM)'"