# Registers PipedriveDedup_Merge: HOURLY 10:15-22:15 -> run_merge.ps1 (Marcella 2026-11-25). Idempotent.
# Run from PowerShell:  .\register_merge.ps1            -> registered DISABLED (default)
#                       .\register_merge.ps1 -Enable    -> registered ENABLED (only when Marcella says so)
#
#   Merges only (dedup_sheet.py); the 20:30 PipedriveDedup_Daily still fills the sheet.
#   1000 actions per day across all runs; 20% token floor protects the daytime jobs.
param([switch]$Enable)
$ErrorActionPreference = "Stop"
$name = "PipedriveDedup_Merge"

if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
    Write-Host "Removing existing task '$name'..."
    Unregister-ScheduledTask -TaskName $name -Confirm:$false
}

$hidden = "$PSScriptRoot\..\..\..\call-load-audit\scripts\scheduled\run_hidden.vbs"
$hidden = (Resolve-Path $hidden).Path
$runner = Join-Path $PSScriptRoot "run_merge.ps1"
if (-not (Test-Path $runner)) { throw "runner not found: $runner" }
$enabled = if ($Enable) { "true" } else { "false" }

$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Hourly 10:15-22:15 Pipedrive dedup merges (API only): acts on the duplicate review sheet decisions and due Scheduled Update rows, at most 1000 per day across all runs, 20 percent token floor.</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-01-01T10:15:00</StartBoundary>
      <Enabled>true</Enabled>
      <Repetition>
        <Interval>PT1H</Interval>
        <Duration>PT12H</Duration>
        <StopAtDurationEnd>false</StopAtDurationEnd>
      </Repetition>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>$env:USERDOMAIN\$env:USERNAME</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <StartWhenAvailable>true</StartWhenAvailable>
    <WakeToRun>true</WakeToRun>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
    <Enabled>$enabled</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>wscript.exe</Command>
      <Arguments>"$hidden" "$runner"</Arguments>
    </Exec>
  </Actions>
</Task>
"@
Register-ScheduledTask -TaskName $name -Xml $xml | Out-Null
$t = Get-ScheduledTask -TaskName $name
Write-Host ("{0}  State={1}" -f $t.TaskName, $t.State)
