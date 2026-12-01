# Scheduled launcher - PipedriveDedup_Daily (about 18:00 Pacific, time set in schedule_table.json).
# API only, companies AND people (Marcella 2026-11-18/19). Uses only the Pipedrive tokens left over
# late in the day (stops at a 20% floor, before the ~21:00 Pacific reset).
#   1. dedup_orgs.py + dedup_persons.py dry runs on today's snapshot (no Pipedrive calls).
#   2. dedup_patterns.py --fill: sure pairs -> "Scheduled to Merge" (merge the next night unless
#      "Do not merge" is ticked), unsure -> "To review", bad data -> "Bad data"; Pattern tab counts.
#   3. dedup_sheet.py: act on her To review Decisions (incl. LinkedIn Lookup, max 200 a night),
#      then merge the Scheduled rows that are due, companies first.
# Replaces PipedriveDedup_Weekly / _Monthly. ASCII-only on purpose.
$ErrorActionPreference = "Continue"
$orgScripts    = Split-Path $PSScriptRoot -Parent
$personScripts = Join-Path (Split-Path (Split-Path $orgScripts -Parent) -Parent) "pipedrive-person-dedup\scripts"
$logDir = "$PSScriptRoot\logs"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$log = "$logDir\dedup_daily_$(Get-Date -Format yyyyMMdd).log"
$py = "C:\Users\marce\AppData\Local\Python\bin\python.exe"
if (-not (Test-Path $py)) { $py = (Get-Command python -ErrorAction SilentlyContinue).Source }
if (-not $py) { $py = "python" }
$env:DEDUP_TOKEN_FLOOR = "0.20"
$maxMerges = $env:DEDUP_MAX_MERGES

"=== $(Get-Date -Format o) pipedrive-dedup-daily START ===" | Out-File -Append -Encoding utf8 $log
& $py "$orgScripts\dedup_orgs.py" 2>&1 | Out-File -Append -Encoding utf8 $log
$orgExit = $LASTEXITCODE
& $py "$personScripts\dedup_persons.py" 2>&1 | Out-File -Append -Encoding utf8 $log
$personExit = $LASTEXITCODE
$fillExit = 1
if ($orgExit -eq 0 -and $personExit -eq 0) {
    & $py "$orgScripts\dedup_patterns.py" --fill 2>&1 | Out-File -Append -Encoding utf8 $log
    $fillExit = $LASTEXITCODE
}
# Marcella 2026-11-25: at most 1000 merges/updates per day, counted across this run AND the hourly
# PipedriveDedup_Merge runs (run_merge.ps1).
$dailyCap = if ($env:DEDUP_DAILY_CAP) { $env:DEDUP_DAILY_CAP } else { "1000" }
if ($maxMerges) {
    & $py "$orgScripts\dedup_sheet.py" --daily-cap $dailyCap --max-merges $maxMerges 2>&1 | Out-File -Append -Encoding utf8 $log
} else {
    & $py "$orgScripts\dedup_sheet.py" --daily-cap $dailyCap 2>&1 | Out-File -Append -Encoding utf8 $log
}
$sheetExit = $LASTEXITCODE
$exitCode = [Math]::Max([Math]::Max($orgExit, $personExit), [Math]::Max($fillExit, $sheetExit))
"RESULT: pipedrive-dedup-daily org_exit=$orgExit person_exit=$personExit fill_exit=$fillExit sheet_exit=$sheetExit" | Out-File -Append -Encoding utf8 $log
"=== $(Get-Date -Format o) pipedrive-dedup-daily END (exit $exitCode) ===" | Out-File -Append -Encoding utf8 $log

if ($exitCode -ne 0) {
    $notify = "c:\Users\marce\.claude\plugins\marketplaces\gocapy-claude-plugin\go-capy-outreach\skills\ai-sdr-manager\scripts\notify_run_failure.py"
    if (Test-Path $notify) {
        $tail = if (Test-Path $log) { (Get-Content $log -Tail 40 -ErrorAction SilentlyContinue) -join "`n" } else { "" }
        $tail | & $py $notify --source PipedriveDedup_Daily --exit "$exitCode" 2>&1 |
            Out-File -Append -Encoding utf8 $log
    }
}
exit $exitCode
