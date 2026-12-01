<#
.SYNOPSIS
  Local CI verification runner for Top-Secret Local-Only repositories (no GitHub remote).

.DESCRIPTION
  Runs modular verification stages locally on Windows without pushing or uploading anything externally,
  including built-in UTF-8 no-BOM, doc header, [TYPE: Slug] cross-link, and path :: symbol anchor checks.
  On any failure, writes a git-patch-compatible Title Case Markdown report directly into
  %USERPROFILE%\Downloads\<Repo Title Case> - Local CI Failure Report.md.
#>
[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$env:GIT_TERMINAL_PROMPT = '0'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$repoRoot = (Get-Location).Path
$folderName = Split-Path -Leaf $repoRoot

function Resolve-RepoTitle {
    param(
        [string]$RepoPath,
        [string]$FallbackName
    )
    $agentsFile = Join-Path $RepoPath 'AGENTS.md'
    if (Test-Path -LiteralPath $agentsFile) {
        $lines = [System.IO.File]::ReadAllLines($agentsFile, [System.Text.Encoding]::UTF8)
        foreach ($line in $lines) {
            if ($line -match '^\s*[-*]\s+\*\*Project Name:\*\*\s*(.+)$') {
                $candidate = ($Matches[1] -replace '\s*\(`[^`]+`\)\s*$', '').Trim().Trim('`')
                if ($candidate -and -not $candidate.StartsWith('[')) {
                    return $candidate
                }
            }
        }
    }
    if (($FallbackName -notmatch '[-_\s]') -and ($FallbackName.Length -gt 1) -and ($FallbackName.Substring(1) -cmatch '[A-Z]')) {
        return $FallbackName
    }
    $parts = ($FallbackName -split '[-_\s]+') | Where-Object { $_ -ne '' }
    $titled = foreach ($p in $parts) {
        if ($p.Length -gt 1) {
            if ($p.Substring(1) -cmatch '[A-Z]') {
                $p
            } else {
                $p.Substring(0, 1).ToUpperInvariant() + $p.Substring(1)
            }
        } else {
            $p.ToUpperInvariant()
        }
    }
    if ($titled) { return ($titled -join ' ') }
    return $FallbackName
}

function Invoke-GitCapture {
    param([string[]]$GitArgs)
    $prevEAP = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $out = & git @GitArgs 2>&1
        return ($out -join "`n").Trim()
    } finally {
        $ErrorActionPreference = $prevEAP
    }
}

function Test-RepoStructureAndDocParity {
    param([string]$RootPath)

    $validator = Join-Path $RootPath 'scripts\validate-repo.py'
    if (-not (Test-Path -LiteralPath $validator -PathType Leaf)) {
        return [pscustomobject]@{
            Passed = $false
            Output = '[ERROR] Missing scripts/validate-repo.py (copy from %USERPROFILE%\.agent-templates\templates\validate-repo.py).'
        }
    }

    $pythonCmd = Get-Command python3 -ErrorAction SilentlyContinue
    if (-not $pythonCmd) { $pythonCmd = Get-Command python -ErrorAction SilentlyContinue }
    if (-not $pythonCmd) {
        return [pscustomobject]@{
            Passed = $false
            Output = '[ERROR] Python 3 not found on PATH; install Python 3 to run scripts/validate-repo.py.'
        }
    }

    $prevEAP = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $out = & $pythonCmd.Source $validator 2>&1
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEAP
    }
    return [pscustomobject]@{
        Passed = ($code -eq 0)
        Output = ($out -join "`n").Trim()
    }
}

# Safety guard: warn if a GitHub remote is configured (those repos should use GitHub-First CI)
$remotes = Invoke-GitCapture @('remote', '-v')
if ($remotes -and -not $Force) {
    Write-Host '[WARN] Git remote detected. Public/remote repos should use GitHub Actions CI.' -ForegroundColor Yellow
    Write-Host '       Re-run with -Force if you intentionally want local verification.' -ForegroundColor Yellow
    exit 2
}

$repoTitle = Resolve-RepoTitle -RepoPath $repoRoot -FallbackName $folderName
$downloadsDir = Join-Path $env:USERPROFILE 'Downloads'
if (-not (Test-Path -LiteralPath $downloadsDir)) {
    New-Item -ItemType Directory -Path $downloadsDir -Force | Out-Null
}

# Customize stages 01-07 for this local-only project ($null skips unconfigured stages).
# Stage 08 runs built-in UTF-8 no-BOM, doc header, [TYPE: Slug] cross-link, and path :: symbol anchor checks out of the box.
$stages = @(
    [ordered]@{ Name = '01 Format & Lint';         Command = $null } # e.g., 'npm run lint'
    [ordered]@{ Name = '02 Static Type Check';     Command = $null } # e.g., 'npx tsc --noEmit'
    [ordered]@{ Name = '03 Unit Tests';            Command = $null } # e.g., 'npm run test:unit'
    [ordered]@{ Name = '04 Integration Tests';     Command = $null } # e.g., 'npm run test:integration'
    [ordered]@{ Name = '05 E2E & UI Tests';        Command = $null } # e.g., 'npx playwright test'
    [ordered]@{ Name = '06 Security & Secrets';    Command = $null } # e.g., 'npm audit --audit-level=high'
    [ordered]@{ Name = '07 Build & Smoke Test';    Command = $null } # e.g., 'npm run build'
    [ordered]@{ Name = '08 Structure & Doc Check'; Command = '__BUILTIN_DOC_PARITY__' }
)

$results = New-Object System.Collections.Generic.List[object]
$failedStage = $null

foreach ($stage in $stages) {
    $stageName = $stage.Name
    $cmd = $stage.Command
    if (-not $cmd) {
        Write-Host "[SKIP] $stageName (no command configured)" -ForegroundColor DarkGray
        $results.Add([pscustomobject]@{ Stage = $stageName; Status = 'SKIPPED'; Command = '(none)'; Output = '' })
        continue
    }

    if ($cmd -eq '__BUILTIN_DOC_PARITY__') {
        Write-Host "[RUN]  $stageName -> Built-in UTF-8, Doc Header, Cross-Link & Anchor Validator" -ForegroundColor Cyan
        $parity = Test-RepoStructureAndDocParity -RootPath $repoRoot
        $exitCode = if ($parity.Passed) { 0 } else { 1 }
        $outputText = $parity.Output
        $displayCmd = 'Built-in Test-RepoStructureAndDocParity'
    } else {
        Write-Host "[RUN]  $stageName -> $cmd" -ForegroundColor Cyan
        $prevEAP = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            $outputLines = & cmd.exe /c $cmd 2>&1
            $exitCode = $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $prevEAP
        }
        $outputText = ($outputLines -join "`n").Trim()
        $displayCmd = $cmd
    }

    if ($exitCode -ne 0) {
        Write-Host "[FAIL] $stageName (exit $exitCode)" -ForegroundColor Red
        $failedStage = [pscustomobject]@{
            Stage   = $stageName
            Status  = "FAILED (exit $exitCode)"
            Command = $displayCmd
            Output  = $outputText
        }
        $results.Add($failedStage)
        break
    }

    Write-Host "[PASS] $stageName" -ForegroundColor Green
    $results.Add([pscustomobject]@{ Stage = $stageName; Status = 'PASSED'; Command = $displayCmd; Output = $outputText })
}

if ($failedStage) {
    $branch = Invoke-GitCapture @('rev-parse', '--abbrev-ref', 'HEAD')
    $sha = Invoke-GitCapture @('rev-parse', 'HEAD')
    $shortSha = if ($sha.Length -ge 8) { $sha.Substring(0, 8) } else { $sha }

    $diffHeading = 'Uncommitted & Staged Changes (`git diff HEAD`)'
    $diffStat = Invoke-GitCapture @('diff', 'HEAD', '--stat', '--no-color')
    $diffPatch = Invoke-GitCapture @('diff', 'HEAD', '--no-color')
    if (-not $diffStat) {
        $diffHeading = 'Latest Commit (`git show HEAD`)'
        $diffStat = Invoke-GitCapture @('show', '--stat', '--no-color', '--format=', 'HEAD')
        $diffPatch = Invoke-GitCapture @('show', '--no-color', '--format=', 'HEAD')
    }
    if ($diffPatch.Length -gt 12000) {
        $diffPatch = $diffPatch.Substring(0, 12000) + "`n... [diff truncated] ..."
    }

    $timestamp = (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss UTC')
    $reportPath = Join-Path $downloadsDir "$repoTitle - Local CI Failure Report.md"

    $md = New-Object System.Collections.Generic.List[string]
    $md.Add("# $repoTitle - Local CI Failure Report")
    $md.Add('')
    $md.Add('## Metadata')
    $md.Add('| Field | Value |')
    $md.Add('| :--- | :--- |')
    $md.Add("| **Repository** | ``$repoTitle`` (Top-Secret Local-Only) |")
    $md.Add("| **Branch** | ``$branch`` |")
    $md.Add("| **Commit** | ``$shortSha`` (``$sha``) |")
    $md.Add("| **Failed Stage** | ``$($failedStage.Stage)`` - ``$($failedStage.Command)`` |")
    $md.Add("| **Generated** | $timestamp |")
    $md.Add('')
    $md.Add('## Stage Ledger')
    $md.Add('| Stage | Status | Command |')
    $md.Add('| :--- | :--- | :--- |')
    foreach ($r in $results) {
        $md.Add("| $($r.Stage) | $($r.Status) | ``$($r.Command)`` |")
    }
    $md.Add('')
    $md.Add('## Failing Stage Output')
    $md.Add('```text')
    $md.Add($(if ($failedStage.Output) { $failedStage.Output } else { '(no output captured)' }))
    $md.Add('```')
    $md.Add('')
    $md.Add("## $diffHeading Summary")
    $md.Add('```text')
    $md.Add($(if ($diffStat) { $diffStat } else { '(no diff available)' }))
    $md.Add('```')
    $md.Add('')
    $md.Add("## $diffHeading Excerpt")
    $md.Add('```diff')
    $md.Add($(if ($diffPatch) { $diffPatch } else { '(no diff available)' }))
    $md.Add('```')
    $md.Add('')
    $md.Add('## Git-Patch Handoff Checklist')
    $md.Add('- Identify exact failing file paths and symbols (`path/to/file.ext :: symbolName`) from the output above.')
    $md.Add('- Generate minimal, verified `.patch` file(s) (`git apply --check`) targeting the exact failing symbols.')

    [System.IO.File]::WriteAllText($reportPath, ($md -join "`n") + "`n", $utf8NoBom)
    Write-Host "[REPORT] Saved patch-ready failure report to: $reportPath" -ForegroundColor Yellow
    exit 1
}

Write-Host "[DONE] All configured local CI stages passed for $repoTitle." -ForegroundColor Green
