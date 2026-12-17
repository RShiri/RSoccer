# Registers \RSoccer\RSoccer_Monday: the weekend's WhoScored scrape, once a week (the user's choice,
# 2026-12-17, instead of the every-15-minutes RSoccer_Update, which stays disabled).
# Every Monday from 07:00, hourly for 12 hours: pythonw tools\sync_all.py --auto. Each tick updates only
# the competitions with matches due (over and not scraped, or saved from FotMob alone in the last 21 days
# while WhoScored is not cooling down), within ws_session.py's budget (8 pages per run, 40 per day).
# A weekend of 30 matches takes the first two or three ticks; the rest end in seconds.
#   powershell -File tools\register_monday_task.ps1
$root = Split-Path -Parent $PSScriptRoot
$pyw = (& py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))").Trim()
$action = New-ScheduledTaskAction -Execute $pyw -Argument "tools\sync_all.py --auto" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At "07:00"
$rep = New-ScheduledTaskTrigger -Once -At "07:00" -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Hours 12)
$trigger.Repetition = $rep.Repetition
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
  -ExecutionTimeLimit (New-TimeSpan -Hours 3) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Monday" -Action $action -Trigger $trigger `
  -Settings $settings -Description "RSoccer: the weekend's WhoScored scrape, Mondays 07:00-19:00 hourly. tools/sync_all.py --auto" -Force | Out-Null
Get-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Monday" | Get-ScheduledTaskInfo | Select-Object TaskName, NextRunTime
