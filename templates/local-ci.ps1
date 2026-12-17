<#
.SYNOPSIS
  Local CI verification runner for Top-Secret Local-Only repositories (no GitHub remote).

.DESCRIPTION
  Runs modular verification stages locally on Windows without pushing or uploading anything externally,
  including built-in UTF-8 no-BOM, JSON, disposable-artifact, and optional path :: symbol anchor checks.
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

function Resolve-FrameworkHome {
    if ($env:AGENT_FRAMEWORK_HOME -and (Test-Path -LiteralPath $env:AGENT_FRAMEWORK_HOME -PathType Container)) {
        return $env:AGENT_FRAMEWORK_HOME
    }
    foreach ($cand in @((Join-Path $env:USERPROFILE '.agent-framework'), (Join-Path $env:USERPROFILE '.agent-templates'))) {
        if (Test-Path -LiteralPath $cand -PathType Container) {
            return $cand
        }
    }
    return (Join-Path $env:USERPROFILE '.agent-framework')
}

function Test-RepoStructureAndDocParity {
    param([string]$RootPath)

    $fwHome = Resolve-FrameworkHome
    $validator = Join-Path $RootPath 'scripts\validate-repo.py'
    if (-not (Test-Path -LiteralPath $validator -PathType Leaf)) {
        return [pscustomobject]@{
            Passed = $false
            Output = "[ERROR] Missing scripts/validate-repo.py (copy from $fwHome\templates\validate-repo.py)."
        }
    }

    $pyInfo = $null
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        try {
            & $pyLauncher.Source -3 -c "import sys" 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) { $pyInfo = [pscustomobject]@{ Exe = $pyLauncher.Source; Args = @('-3') } }
        } catch { Write-Verbose "py -3 probe failed: $_" }
    }
    if (-not $pyInfo) {
        foreach ($n in @('python3', 'python')) {
            foreach ($c in @(Get-Command $n -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -and ($_.Source -notlike '*\WindowsApps\*') })) {
                try {
                    & $c.Source -c "import sys" 2>$null | Out-Null
                    if ($LASTEXITCODE -eq 0) { $pyInfo = [pscustomobject]@{ Exe = $c.Source; Args = @() }; break }
                } catch { Write-Verbose "Python candidate probe failed: $_" }
            }
            if ($pyInfo) { break }
        }
    }
    if (-not $pyInfo) {
        return [pscustomobject]@{
            Passed = $false
            Output = '[ERROR] Working Python 3 not found on PATH; install Python 3 to run scripts/validate-repo.py.'
        }
    }

    $prevEAP = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $out = & $pyInfo.Exe @($pyInfo.Args) $validator 2>&1
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEAP
    }
    $lines = @()
    $lines += ($out -join "`n").Trim()

    # Non-blocking doc-impact advisory when local Agents Framework is available
    $docsUpdate = Join-Path $fwHome 'skills\repo-sync\scripts\docs_update.py'
    if ($code -eq 0 -and (Test-Path -LiteralPath $docsUpdate -PathType Leaf)) {
        try {
            $ErrorActionPreference = 'Continue'
            $impRaw = & $pyInfo.Exe @($pyInfo.Args) $docsUpdate --repo $RootPath --phase pre --no-gitnexus --json 2>$null
            if ($LASTEXITCODE -eq 0 -and $impRaw) {
                $impObj = ($impRaw -join "`n") | ConvertFrom-Json
                $locs = @($impObj.pre.impact.affected_locations)
                if ($locs.Count -gt 0) {
                    $lines += "[DOC-IMPACT] $($locs.Count) doc location(s) affected by uncommitted changes:"
                    foreach ($loc in ($locs | Select-Object -First 8)) {
                        $lines += "  - $($loc.doc_id) :: $($loc.heading) (L$($loc.line))"
                    }
                }
            }
        } catch {
            Write-Verbose "Doc-impact advisory skipped: $_"
        } finally {
            $ErrorActionPreference = $prevEAP
        }
    }

    return [pscustomobject]@{
        Passed = ($code -eq 0)
        Output = ($lines -join "`n").Trim()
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
# Stage 08 runs built-in UTF-8 no-BOM, JSON, disposable-artifact, and optional path :: symbol anchor checks out of the box.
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
        Write-Host "[RUN]  $stageName -> Built-in Structure, UTF-8 & Symbol Anchor Validator" -ForegroundColor Cyan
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
    $reporter = Join-Path $repoRoot 'scripts\report-ci-failure.py'
    $pyInfo2 = $null
    $pyL2 = Get-Command py -ErrorAction SilentlyContinue
    if ($pyL2) {
        try { & $pyL2.Source -3 -c "import sys" 2>$null | Out-Null; if ($LASTEXITCODE -eq 0) { $pyInfo2 = [pscustomobject]@{ Exe = $pyL2.Source; Args = @('-3') } } } catch { Write-Verbose "py -3 probe failed: $_" }
    }
    if (-not $pyInfo2) {
        foreach ($n in @('python3', 'python')) {
            foreach ($c in @(Get-Command $n -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -and ($_.Source -notlike '*\WindowsApps\*') })) {
                try { & $c.Source -c "import sys" 2>$null | Out-Null; if ($LASTEXITCODE -eq 0) { $pyInfo2 = [pscustomobject]@{ Exe = $c.Source; Args = @() }; break } } catch { Write-Verbose "Python candidate probe failed: $_" }
            }
            if ($pyInfo2) { break }
        }
    }

    $ciLogDir = Join-Path $repoRoot '.ci-logs'
    if (-not (Test-Path -LiteralPath $ciLogDir)) {
        New-Item -ItemType Directory -Path $ciLogDir -Force | Out-Null
    }
    $resultsJson = Join-Path $ciLogDir 'local-results.json'
    $payload = [ordered]@{
        repoTitle   = $repoTitle
        results     = $results
        failedStage = $failedStage
    } | ConvertTo-Json -Depth 5
    [System.IO.File]::WriteAllText($resultsJson, $payload, $utf8NoBom)

    if ((Test-Path -LiteralPath $reporter -PathType Leaf) -and $pyInfo2) {
        & $pyInfo2.Exe @($pyInfo2.Args) $reporter --mode local --results-json $resultsJson --output-dir $downloadsDir
    } else {
        $fallbackPath = Join-Path $downloadsDir "$repoTitle - Local CI Failure Report.md"
        $fallbackBody = "# $repoTitle - Local CI Failure Report`n`nFailed Stage: $($failedStage.Stage) ($($failedStage.Command))`n`n``````text`n$($failedStage.Output)`n``````"
        [System.IO.File]::WriteAllText($fallbackPath, $fallbackBody + "`n", $utf8NoBom)
        Write-Host "[REPORT] Saved fallback failure report to: $fallbackPath" -ForegroundColor Yellow
    }
    exit 1
}

# Non-blocking doc & tag staleness advisory
$inGit = Invoke-GitCapture @('rev-parse', '--is-inside-work-tree')
if ($inGit -eq 'true') {
    $headTags = (Invoke-GitCapture @('tag', '--points-at', 'HEAD')) -split "`r?`n" | Where-Object { $_ -match '^v?\d+\.\d+' }
    $lastDocSha = Invoke-GitCapture @('log', '-n', '1', '--format=%H', '--', 'docs/', 'README.md', 'AGENTS.md')
    $nonDocCount = 0
    if ($lastDocSha) {
        $rawCnt = Invoke-GitCapture @('rev-list', '--count', "$lastDocSha..HEAD")
        if ($rawCnt -match '^\d+$') { $nonDocCount = [int]$rawCnt }
    }
    if ($headTags.Count -gt 0 -and $nonDocCount -gt 0) {
        Write-Host "[WARN] Release tag(s) ($($headTags -join ', ')) have $nonDocCount commit(s) since last docs/ update. Consider running repo-sync + ops-kit." -ForegroundColor Yellow
    } elseif ($nonDocCount -ge 5) {
        Write-Host "[WARN] $nonDocCount non-doc commit(s) piled up since last docs/ update. Consider running repo-sync." -ForegroundColor Yellow
    }
}

Write-Host "[DONE] All configured local CI stages passed for $repoTitle." -ForegroundColor Green
