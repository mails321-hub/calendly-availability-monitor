$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonwExe = Join-Path $ProjectDir ".venv\Scripts\pythonw.exe"

$Action = New-ScheduledTaskAction -Execute $PythonwExe -Argument "monitor.py" -WorkingDirectory $ProjectDir
$Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 10) -RepetitionDuration (New-TimeSpan -Days 3650)
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName "CalendlyMonitor" -Action $Action -Trigger $Trigger -Settings $Settings `
    -Description "Polls Calendly availability for the Salla partner-review booking page and emails when a new slot opens within the lookahead window." `
    -Force

Get-ScheduledTask -TaskName "CalendlyMonitor" | Select-Object TaskName, State
