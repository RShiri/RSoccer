# Registers \RSoccer\RSoccer_Ligat: Ligat HaAl's own updater, apart from every other league (the user's choice,
# 2026-12-22). Daily at 10:00, or when the computer is next on: pythonw XLIGAT\ligat\round_update.py. A round goes on
# the site once, two days after its last match, from the Sofascore file the user saves by hand (Downloads); with no
# file yet it shows a Windows notification asking for it. Never contacts WhoScored.
#   powershell -File tools\register_ligat_task.ps1
$root = Split-Path -Parent $PSScriptRoot
$repo = Join-Path (Split-Path -Parent $root) "XLIGAT"
$pyw = (& py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))").Trim()
$action = New-ScheduledTaskAction -Execute $pyw -Argument "ligat\round_update.py" -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Daily -At "10:00"
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
  -ExecutionTimeLimit (New-TimeSpan -Hours 2) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Ligat" -Action $action -Trigger $trigger `
  -Settings $settings -Description "RSoccer: Ligat HaAl, once per round, two days after its last match. XLIGAT/ligat/round_update.py" -Force | Out-Null
Get-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Ligat" | Get-ScheduledTaskInfo | Select-Object TaskName, NextRunTime
