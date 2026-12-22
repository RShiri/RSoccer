# Registers \RSoccer\RSoccer_Fixtures: every 3 hours, pythonw tools\fixtures_update.py (see that file).
# FotMob only: fixtures, kick-off times and results, no Chrome, no WhoScored. It does not replace
# \RSoccer\RSoccer_Update (the full scrape updater), which stays as the user left it (disabled).
#   powershell -File tools\register_fixtures_task.ps1
$root = Split-Path -Parent $PSScriptRoot
$pyw = (& py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))").Trim()
$action = New-ScheduledTaskAction -Execute $pyw -Argument "tools\fixtures_update.py" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(10) -RepetitionInterval (New-TimeSpan -Hours 3)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
  -ExecutionTimeLimit (New-TimeSpan -Hours 3) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Fixtures" -Action $action -Trigger $trigger `
  -Settings $settings -Description "RSoccer: fixtures and results from FotMob only (no scraping). tools/fixtures_update.py" -Force | Out-Null
Get-ScheduledTask -TaskPath "\RSoccer\" | Select-Object TaskName, State
