<#
.SYNOPSIS
  Idempotently registers the daily 03:00 AgentsFramework-Nightly Windows Scheduled Task.
#>
[CmdletBinding()]
param(
    [string]$TaskName = 'AgentsFramework-Nightly',
    [string]$Time = '03:00',
    [switch]$WhatIf
)

$ErrorActionPreference = 'Stop'
$scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }
$nightlyPy = Join-Path $scriptDir 'nightly.py'
if (-not (Test-Path -LiteralPath $nightlyPy -PathType Leaf)) {
    throw "nightly.py not found at $nightlyPy"
}

$pyCmd = Get-Command py -ErrorAction SilentlyContinue
if (-not $pyCmd) {
    throw 'py launcher not found on PATH.'
}

$action = New-ScheduledTaskAction -Execute $pyCmd.Source -Argument "-3 `"$nightlyPy`"" -WorkingDirectory (Split-Path -Parent $scriptDir)
$trigger = New-ScheduledTaskTrigger -Daily -At $Time
$settings = New-ScheduledTaskSettingsSet -Hidden -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

if ($WhatIf) {
    Write-Host "[WHATIF] Would register scheduled task '$TaskName' daily at $Time :" -ForegroundColor Cyan
    Write-Host "  Execute: $($pyCmd.Source) -3 `"$nightlyPy`"" -ForegroundColor Gray
    exit 0
}

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "[OK] Registered scheduled task '$TaskName' (daily at $Time)." -ForegroundColor Green
