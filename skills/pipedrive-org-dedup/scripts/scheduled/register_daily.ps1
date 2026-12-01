# Registers PipedriveDedup_Daily (removes any prior copy AND the retired _Weekly and _Monthly). Idempotent.
# Run from PowerShell:  .\register_daily.ps1            -> registered DISABLED (default)
#                       .\register_daily.ps1 -Enable    -> registered ENABLED (only when Marcella says so)
#
#   PipedriveDedup_Daily : DAILY @18:00 -> run_daily.ps1 (time kept in schedule_table.json)
#   API-only dedup: fill the review sheet, act on her Decisions, merge Scheduled rows the next night.
#
# 18:00 Pacific (was 20:30; Marcella closes the laptop ~19:00, 2026-11-25) spends leftover Pipedrive tokens before the ~21:00 reset. ASCII-only file.
param([switch]$Enable)
$ErrorActionPreference = "Stop"
$name = "PipedriveDedup_Daily"
foreach ($old in @("PipedriveDedup_Weekly")) { if (Get-ScheduledTask -TaskName $old -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $old -Confirm:$false } }
if (Get-ScheduledTask -TaskName "PipedriveDedup_Monthly" -ErrorAction SilentlyContinue) {
    Write-Host "Removing retired task 'PipedriveDedup_Monthly'..."
    Unregister-ScheduledTask -TaskName "PipedriveDedup_Monthly" -Confirm:$false
}

if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
    Write-Host "Removing existing task '$name'..."
    Unregister-ScheduledTask -TaskName $name -Confirm:$false
}

$hidden = "$PSScriptRoot\..\..\..\call-load-audit\scripts\scheduled\run_hidden.vbs"
$hidden = (Resolve-Path $hidden).Path
$runner = Join-Path $PSScriptRoot "run_daily.ps1"
if (-not (Test-Path $runner)) { throw "runner not found: $runner" }
$enabled = if ($Enable) { "true" } else { "false" }

$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Daily 18:00 Pipedrive dedup (API only): fills the duplicate review Google Sheet, acts on Marcella decisions, merges Scheduled to Merge rows the night after they were added unless Do not merge is ticked.</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-01-01T18:00:00</StartBoundary>
      <Enabled>true</Enabled>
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
    <ExecutionTimeLimit>PT3H</ExecutionTimeLimit>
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
