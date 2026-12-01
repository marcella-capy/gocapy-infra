# Scheduled launcher - PipedriveDedup_Merge (hourly while the laptop is open, 10:15-22:15 Pacific;
# start time in schedule_table.json). Marcella 2026-11-25: "Kodie can do 1000 merges/updates per day,
# whenever the computer is open it can run."
# Runs ONLY dedup_sheet.py (her To review Decisions + due Scheduled Update rows). No dry runs, no sheet
# fill - the 20:30 PipedriveDedup_Daily still does those. Stops at 1000 actions per calendar day
# (all runs together) and at the 20% Pipedrive token floor so daytime jobs keep their share.
# ASCII-only on purpose.
$ErrorActionPreference = "Continue"
$orgScripts = Split-Path $PSScriptRoot -Parent
$logDir = "$PSScriptRoot\logs"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$log = "$logDir\dedup_merge_$(Get-Date -Format yyyyMMdd).log"
$py = "C:\Users\marce\AppData\Local\Python\bin\python.exe"
if (-not (Test-Path $py)) { $py = (Get-Command python -ErrorAction SilentlyContinue).Source }
if (-not $py) { $py = "python" }
$env:DEDUP_TOKEN_FLOOR = "0.20"
$dailyCap = if ($env:DEDUP_DAILY_CAP) { $env:DEDUP_DAILY_CAP } else { "1000" }

"=== $(Get-Date -Format o) pipedrive-dedup-merge START ===" | Out-File -Append -Encoding utf8 $log
& $py "$orgScripts\dedup_sheet.py" --daily-cap $dailyCap --max-lookups 0 2>&1 | Out-File -Append -Encoding utf8 $log
$exitCode = $LASTEXITCODE
"RESULT: pipedrive-dedup-merge sheet_exit=$exitCode" | Out-File -Append -Encoding utf8 $log
"=== $(Get-Date -Format o) pipedrive-dedup-merge END (exit $exitCode) ===" | Out-File -Append -Encoding utf8 $log

# Exit 3 = some rows "Not done" (shown on the sheet) - not worth an hourly alert. Alert only on a crash.
if ($exitCode -ne 0 -and $exitCode -ne 3) {
    $notify = "c:\Users\marce\.claude\plugins\marketplaces\gocapy-claude-plugin\go-capy-outreach\skills\ai-sdr-manager\scripts\notify_run_failure.py"
    if (Test-Path $notify) {
        $tail = if (Test-Path $log) { (Get-Content $log -Tail 40 -ErrorAction SilentlyContinue) -join "`n" } else { "" }
        $tail | & $py $notify --source PipedriveDedup_Merge --exit "$exitCode" 2>&1 |
            Out-File -Append -Encoding utf8 $log
    }
}
exit $exitCode
