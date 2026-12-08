# Registers THE one scheduled task that keeps every competition on RSoccer up to date:
# \RSoccer\RSoccer_Update, every 15 min, pythonw tools\sync_all.py --auto (see that file).
# It replaces the per-site tasks, which this script disables (not deletes): LaLiga_AutoUpdate,
# LaLiga_WeeklyUpdate, UCL_AutoUpdate, EPL_WeeklyUpdate, and the older RSoccer_Sync.
#   powershell -File tools\register_update_task.ps1
$root = Split-Path -Parent $PSScriptRoot
$py = (Get-Command py).Source
$pyw = (& py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))").Trim()
$action = New-ScheduledTaskAction -Execute $pyw -Argument "tools\sync_all.py --auto" -WorkingDirectory $root
$start = (Get-Date).AddMinutes(5)
$trigger = New-ScheduledTaskTrigger -Once -At $start -RepetitionInterval (New-TimeSpan -Minutes 15)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
  -ExecutionTimeLimit (New-TimeSpan -Hours 8) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Update" -Action $action -Trigger $trigger `
  -Settings $settings -Description "RSoccer: update every competition (scrape, build, publish). tools/sync_all.py" -Force | Out-Null
foreach ($t in @(@("\LaLiga\","LaLiga_AutoUpdate"), @("\LaLiga\","LaLiga_WeeklyUpdate"), @("\UCL\","UCL_AutoUpdate"),
                 @("\EPL\","EPL_WeeklyUpdate"), @("\RSoccer\","RSoccer_Sync"))) {
  $x = Get-ScheduledTask -TaskPath $t[0] -TaskName $t[1] -ErrorAction SilentlyContinue
  if ($x -and $x.State -ne "Disabled") { Disable-ScheduledTask -TaskPath $t[0] -TaskName $t[1] | Out-Null; "disabled $($t[0])$($t[1])" }
}
Get-ScheduledTask -TaskPath "\RSoccer\" -TaskName "RSoccer_Update" | Select-Object TaskName, State
