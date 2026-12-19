# Registers \RSoccer\RSoccer_Catchup: the daily safety net (the user's choice, 2026-12-19, copied from the
# World Cup's WC2026_Catchup). Every day at 09:00, or when the computer is next on:
# pythonw tools\sync_all.py --catchup. It lists the matches that are over and not scraped yet; none = it ends
# in seconds, otherwise only those competitions are updated, within ws_session.py's WhoScored budget.
#   powershell -File tools\register_catchup_task.ps1
$root = Split-Path -Parent $PSScriptRoot
$pyw = (& py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))").Trim()
$action = New-ScheduledTaskAction -Execute $pyw -Argument "tools\sync_all.py --catchup" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At "09:00"
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
  -ExecutionTimeLimit (New-TimeSpan -Hours 4) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Catchup" -Action $action -Trigger $trigger `
  -Settings $settings -Description "RSoccer: daily catch-up of matches that are over and not scraped. tools/sync_all.py --catchup" -Force | Out-Null
Get-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Catchup" | Get-ScheduledTaskInfo | Select-Object TaskName, NextRunTime
