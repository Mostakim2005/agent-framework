<#
.SYNOPSIS
  Symlink/HardLink synchronization and Section 8 preference extraction across all AI agent harnesses.

.DESCRIPTION
  Links master AGENTS.md (SymbolicLink -> HardLink -> copy fallback) to all 7 harnesses:
  1. Antigravity       : %USERPROFILE%\.gemini\AGENTS.md
  2. DeepSeek Harness  : %USERPROFILE%\.dsh\AGENTS.md
  3. OpenCode          : %USERPROFILE%\.config\opencode\AGENTS.md
  4. Command Code      : %USERPROFILE%\.commandcode\AGENTS.md
  5. Claude Code       : %USERPROFILE%\.claude\CLAUDE.md
  6. Codex / ChatGPT   : %USERPROFILE%\.codex\AGENTS.md
  7. Freebuff          : %USERPROFILE%\.AGENTS.md

  Also registers ~/.agent-templates/skills in Antigravity's ~/.gemini/config/skills.json
  (removing legacy .agent-templates junctions there) and links (via NTFS Directory Junctions,
  with folder-copy fallback) every skill in %USERPROFILE%\.agent-templates\skills\* into the
  other 4 skill directories.

  Pass -Extract to generate SECTION8_REVIEW.md (harness link status + unique Section 8 prefs)
  without modifying links or pushing to GitHub.
#>
[CmdletBinding()]
param(
    [string]$TemplatesDir,
    [string]$CommitMessage,
    [string]$OutputFile,
    [switch]$Extract,
    [switch]$NoGitPush,
    [switch]$CopyOnly,
    [switch]$SyncMcps
)

$ErrorActionPreference = 'Stop'
$env:GIT_TERMINAL_PROMPT = '0'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

if (-not $TemplatesDir) {
    $TemplatesDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }
}
if (-not $TemplatesDir) {
    $TemplatesDir = (Join-Path $env:USERPROFILE '.agent-templates')
}

$masterPath = (Resolve-Path -LiteralPath (Join-Path $TemplatesDir 'AGENTS.md')).Path
if (-not (Test-Path -LiteralPath $masterPath)) {
    throw "Master protocol not found: $masterPath"
}

$harnesses = [ordered]@{
    'Antigravity'     = (Join-Path $env:USERPROFILE '.gemini\AGENTS.md')
    'DeepSeekHarness' = (Join-Path $env:USERPROFILE '.dsh\AGENTS.md')
    'OpenCode'        = (Join-Path $env:USERPROFILE '.config\opencode\AGENTS.md')
    'CommandCode'     = (Join-Path $env:USERPROFILE '.commandcode\AGENTS.md')
    'ClaudeCode'      = (Join-Path $env:USERPROFILE '.claude\CLAUDE.md')
    'Codex'           = (Join-Path $env:USERPROFILE '.codex\AGENTS.md')
    'Freebuff'        = (Join-Path $env:USERPROFILE '.AGENTS.md')
}

$skillRoots = [ordered]@{
    'ClaudeCode'  = (Join-Path $env:USERPROFILE '.claude\skills')
    'Codex'       = (Join-Path $env:USERPROFILE '.codex\skills')
    'OpenCode'    = (Join-Path $env:USERPROFILE '.config\opencode\skills')
    'AgentsStd'   = (Join-Path $env:USERPROFILE '.agents\skills')
}

function Get-TextHash([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

function Get-MasterLinkKind([string]$Path, [string]$MasterFullPath) {
    if (-not (Test-Path -LiteralPath $Path)) { return 'Missing' }
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.LinkType -eq 'SymbolicLink') {
        $targets = @($item.Target)
        if ($targets.Count -gt 0 -and $targets[0]) {
            try {
                if ((Resolve-Path -LiteralPath $targets[0] -ErrorAction Stop).Path -ieq $MasterFullPath) {
                    return 'SymbolicLink'
                }
            } catch {
                return 'BrokenSymlink'
            }
        }
        return 'OtherSymlink'
    }
    if ($item.LinkType -eq 'HardLink') {
        foreach ($t in @($item.Target)) {
            if (-not $t) { continue }
            try {
                if ((Resolve-Path -LiteralPath $t -ErrorAction Stop).Path -ieq $MasterFullPath) {
                    return 'HardLink'
                }
            } catch {
                continue
            }
        }
        return 'OtherHardLink'
    }
    return 'DetachedCopy'
}

function Test-PointsToMaster([string]$Path, [string]$MasterFullPath) {
    $kind = Get-MasterLinkKind -Path $Path -MasterFullPath $MasterFullPath
    return ($kind -eq 'SymbolicLink' -or $kind -eq 'HardLink')
}

function Test-DirPointsToSource([string]$DestDir, [string]$SourceFullPath) {
    if (-not (Test-Path -LiteralPath $DestDir)) { return $false }
    $item = Get-Item -LiteralPath $DestDir -Force
    if (($item.LinkType -ne 'Junction') -and ($item.LinkType -ne 'SymbolicLink')) { return $false }
    $targets = @($item.Target)
    if ($targets.Count -eq 0 -or -not $targets[0]) { return $false }
    try {
        $resolvedTarget = (Resolve-Path -LiteralPath $targets[0] -ErrorAction Stop).Path
        return ($resolvedTarget -ieq $SourceFullPath)
    } catch {
        return $false
    }
}

function Invoke-SafeDirOrLinkCleanup([string]$TargetDir) {
    if (-not (Test-Path -LiteralPath $TargetDir)) { return }
    $item = Get-Item -LiteralPath $TargetDir -Force
    $isReparse = [bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
    if ($isReparse) {
        [System.IO.Directory]::Delete($item.FullName, $false)
    } else {
        Remove-Item -LiteralPath $item.FullName -Recurse -Force
    }
}

function Invoke-SkillFolderCopy([string]$SourceDir, [string]$DestDir) {
    if (-not (Test-Path -LiteralPath $DestDir)) {
        New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
    }
    $files = Get-ChildItem -LiteralPath $SourceDir -Recurse -File
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($SourceDir.Length).TrimStart('\', '/')
        $outPath = Join-Path $DestDir $rel
        $outParent = Split-Path -Parent $outPath
        if (-not (Test-Path -LiteralPath $outParent)) {
            New-Item -ItemType Directory -Path $outParent -Force | Out-Null
        }
        Copy-Item -LiteralPath $f.FullName -Destination $outPath -Force
    }
}

function Get-Section8Pref([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    $lines = [System.IO.File]::ReadAllLines($Path, [System.Text.Encoding]::UTF8)
    $inSection8 = $false
    $prefs = @()
    foreach ($line in $lines) {
        if ($line -match '^##\s+8\.') {
            $inSection8 = $true
            continue
        }
        if ($inSection8 -and $line -match '^##\s+') {
            break
        }
        if ($inSection8 -and $line -match '^\s*-\s+\[PREF:') {
            $prefs += $line.Trim()
        }
    }
    return $prefs
}

function Invoke-ExtractSection8([string]$MasterFullPath, [string]$OutPath) {
    $targets = [ordered]@{ 'Master' = $MasterFullPath }
    foreach ($entry in $harnesses.GetEnumerator()) {
        $targets[$entry.Key] = $entry.Value
    }

    $prefSources = [ordered]@{}
    $statusRows = New-Object System.Collections.Generic.List[string]

    foreach ($entry in $targets.GetEnumerator()) {
        $name = $entry.Key
        $path = $entry.Value
        $status = if ($name -eq 'Master') {
            'Master'
        } else {
            switch (Get-MasterLinkKind -Path $path -MasterFullPath $MasterFullPath) {
                'SymbolicLink'  { 'Symlinked to Master' }
                'HardLink'      { 'HardLinked to Master' }
                'BrokenSymlink' { 'Broken Symlink' }
                'OtherSymlink'  { 'Symlink (Other Target)' }
                'OtherHardLink' { 'HardLink (Other Target)' }
                'Missing'       { 'Missing' }
                default         { 'Detached Copy' }
            }
        }
        $prefs = Get-Section8Pref $path
        $statusRows.Add("| $name | $status | $($prefs.Count) |")

        foreach ($pref in $prefs) {
            if (-not $prefSources.Contains($pref)) {
                $prefSources[$pref] = New-Object System.Collections.Generic.List[string]
            }
            if (-not $prefSources[$pref].Contains($name)) {
                $prefSources[$pref].Add($name)
            }
        }
    }

    $timestamp = (Get-Date).ToString('yyyy-MM-dd HH:mm')
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('# Section 8 Preference Extraction Report')
    [void]$sb.AppendLine("Generated: $timestamp")
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Harness Link Status')
    [void]$sb.AppendLine('| Harness | Status | Section 8 Entries |')
    [void]$sb.AppendLine('| --- | --- | --- |')
    foreach ($row in $statusRows) {
        [void]$sb.AppendLine($row)
    }
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine("## Unique Section 8 Preferences ($($prefSources.Count))")

    if ($prefSources.Count -eq 0) {
        [void]$sb.AppendLine('*(No Section 8 preferences found across Master or any harness.)*')
    } else {
        foreach ($kv in $prefSources.GetEnumerator()) {
            $sources = ($kv.Value -join ', ')
            $flag = if (-not $kv.Value.Contains('Master')) { ' **[NOT IN MASTER YET]**' } else { '' }
            [void]$sb.AppendLine("$($kv.Key) *(from: $sources)*$flag")
        }
    }

    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Frontier LLM Consolidation Prompt')
    [void]$sb.AppendLine('> Consolidate the unique Section 8 preferences above into Sections 1-7 of master `AGENTS.md` without duplicating existing rules, clear the consolidated bullets from Section 8, and run `run-sync.bat` to push to GitHub.')

    [System.IO.File]::WriteAllText($OutPath, $sb.ToString(), $utf8NoBom)
    Write-Host "[DONE] Extracted $($prefSources.Count) unique Section 8 preference(s) -> $OutPath" -ForegroundColor Green
}

if ($Extract) {
    $resolvedOut = if ($OutputFile) { $OutputFile } else { Join-Path $TemplatesDir 'SECTION8_REVIEW.md' }
    Invoke-ExtractSection8 -MasterFullPath $masterPath -OutPath $resolvedOut
    exit 0
}

function Invoke-Git([string[]]$GitArgs) {
    $prevEAP = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $output = & git -C $TemplatesDir @GitArgs 2>&1
    } finally {
        $ErrorActionPreference = $prevEAP
    }
    if ($LASTEXITCODE -ne 0) {
        throw "git $($GitArgs -join ' ') failed (exit $LASTEXITCODE):`n$($output -join "`n")"
    }
    return $output
}

function Get-AutoCommitMessage([string[]]$StatusLines, [int]$RescuedCount) {
    $changedPaths = New-Object System.Collections.Generic.List[string]
    $scopes = New-Object System.Collections.Generic.List[string]

    foreach ($raw in $StatusLines) {
        $line = "$raw"
        if ($line.Length -lt 4) { continue }
        $pathPart = $line.Substring(3).Trim().Trim('"')
        if ($pathPart -match ' -> ') {
            $pathPart = ($pathPart -split ' -> ')[-1].Trim().Trim('"')
        }
        $norm = $pathPart -replace '\\', '/'
        if (-not $changedPaths.Contains($norm)) {
            $changedPaths.Add($norm)
        }

        $scope = if ($norm -eq 'AGENTS.md') {
            'agents'
        } elseif ($norm -eq 'AUDITS.md' -or $norm -eq 'UIUX.md') {
            'audits'
        } elseif ($norm.StartsWith('skills/')) {
            'skills'
        } elseif ($norm.StartsWith('templates/')) {
            'templates'
        } elseif ($norm.StartsWith('.github/')) {
            'ci'
        } elseif ($norm.EndsWith('.ps1') -or $norm.EndsWith('.bat')) {
            'sync'
        } else {
            'repo'
        }
        if (-not $scopes.Contains($scope)) {
            $scopes.Add($scope)
        }
    }

    $scopeTag = if ($scopes.Count -gt 0) { ($scopes -join ',') } else { 'agents' }
    if ($changedPaths.Count -eq 1 -and $changedPaths[0] -eq 'AGENTS.md') {
        if ($RescuedCount -gt 0) {
            return "chore(agents): rescue $RescuedCount Section 8 pref(s) and sync AGENTS.md"
        }
        return 'chore(agents): sync AGENTS.md across all agent harnesses'
    }

    $preview = @($changedPaths | Select-Object -First 4) -join ', '
    $suffix = if ($changedPaths.Count -gt 4) { " (+$($changedPaths.Count - 4) more)" } else { '' }
    if ($RescuedCount -gt 0) {
        return "chore($scopeTag): rescue $RescuedCount pref(s) and sync $preview$suffix"
    }
    return "chore($scopeTag): sync $preview$suffix"
}

# Step 1: Rescue any unique Section 8 preferences from detached/non-linked harness copies
$masterPrefs = Get-Section8Pref $masterPath
$rescuedPrefs = New-Object System.Collections.Generic.List[string]

foreach ($entry in $harnesses.GetEnumerator()) {
    $hName = $entry.Key
    $hPath = $entry.Value
    if ((Test-Path -LiteralPath $hPath) -and -not (Test-PointsToMaster $hPath $masterPath)) {
        $hPrefs = Get-Section8Pref $hPath
        foreach ($pref in $hPrefs) {
            if (($masterPrefs -notcontains $pref) -and (-not $rescuedPrefs.Contains($pref))) {
                $rescuedPrefs.Add($pref)
                Write-Host "[RESCUE] Found new Section 8 preference in detached '$hName': $pref" -ForegroundColor Cyan
            }
        }
    }
}

if ($rescuedPrefs.Count -gt 0) {
    $masterText = [System.IO.File]::ReadAllText($masterPath, [System.Text.Encoding]::UTF8).TrimEnd()
    $appendBlock = ($rescuedPrefs -join "`n")
    [System.IO.File]::WriteAllText($masterPath, "$masterText`n$appendBlock`n", $utf8NoBom)
    Write-Host "[RESCUE] Appended $($rescuedPrefs.Count) preference(s) into Master AGENTS.md Section 8." -ForegroundColor Green
}

$masterContent = [System.IO.File]::ReadAllText($masterPath, [System.Text.Encoding]::UTF8)
$masterHash = Get-TextHash $masterPath
$copyFallbackHit = $false

# Step 2: Ensure every harness AGENTS.md is linked to Master (SymbolicLink -> HardLink -> copy fallback)
foreach ($entry in $harnesses.GetEnumerator()) {
    $hName = $entry.Key
    $hPath = $entry.Value
    $hDir = Split-Path -Parent $hPath
    if (-not (Test-Path -LiteralPath $hDir)) {
        New-Item -ItemType Directory -Path $hDir -Force | Out-Null
    }

    $linkKind = Get-MasterLinkKind -Path $hPath -MasterFullPath $masterPath
    if (-not $CopyOnly -and ($linkKind -eq 'SymbolicLink' -or $linkKind -eq 'HardLink')) {
        Write-Host "  = $hName AGENTS.md is linked ($linkKind) to Master." -ForegroundColor Gray
        continue
    }

    if (-not $CopyOnly) {
        $linked = $false
        foreach ($tryKind in @('SymbolicLink', 'HardLink')) {
            try {
                if (Test-Path -LiteralPath $hPath) {
                    Remove-Item -LiteralPath $hPath -Force
                }
                New-Item -ItemType $tryKind -Path $hPath -Target $masterPath -Force | Out-Null
                Write-Host "  -> Linked $hName AGENTS.md via $tryKind ($hPath -> Master)" -ForegroundColor Green
                $linked = $true
                break
            } catch {
                continue
            }
        }
        if ($linked) { continue }
        $copyFallbackHit = $true
    }

    $currentHash = Get-TextHash $hPath
    if ($currentHash -ne $masterHash) {
        [System.IO.File]::WriteAllText($hPath, $masterContent, $utf8NoBom)
        Write-Host "  -> Copied Master to $hName ($hPath)" -ForegroundColor Yellow
    } else {
        Write-Host "  = $hName copy is in sync." -ForegroundColor Gray
    }
}

if ($copyFallbackHit) {
    Write-Host '[TIP] SymbolicLink and HardLink both failed (cross-volume or permissions). Used safe file copy instead.' -ForegroundColor Yellow
}

function Sync-AntigravitySkillsConfig([string]$SkillsSourceRoot) {
    $agyConfigDir = Join-Path $env:USERPROFILE '.gemini\config'
    if (-not (Test-Path -LiteralPath $agyConfigDir)) {
        New-Item -ItemType Directory -Path $agyConfigDir -Force | Out-Null
    }
    $skillsJsonPath = Join-Path $agyConfigDir 'skills.json'
    $targetEntryPath = '~/.agent-templates/skills'

    $configObj = $null
    if (Test-Path -LiteralPath $skillsJsonPath) {
        $rawJson = [System.IO.File]::ReadAllText($skillsJsonPath, [System.Text.Encoding]::UTF8).Trim()
        if ($rawJson) {
            $configObj = $rawJson | ConvertFrom-Json
        }
    }

    $entriesList = @()
    $hasTarget = $false
    if ($configObj -and ($configObj.PSObject.Properties.Name -contains 'entries') -and $configObj.entries) {
        foreach ($e in @($configObj.entries)) {
            $entriesList += $e
            if ($e.path -and ($e.path -eq $targetEntryPath)) {
                $hasTarget = $true
            }
        }
    }

    if (-not $hasTarget) {
        $entriesList += [pscustomobject]@{ path = $targetEntryPath }
        $outObj = [ordered]@{}
        if ($configObj -and ($configObj.PSObject.Properties.Name -contains 'inherits') -and $configObj.inherits) {
            $outObj['inherits'] = @($configObj.inherits)
        }
        $outObj['entries'] = @($entriesList)
        $jsonText = ($outObj | ConvertTo-Json -Depth 6) + "`n"
        [System.IO.File]::WriteAllText($skillsJsonPath, $jsonText, $utf8NoBom)
        Write-Host "  -> Registered $targetEntryPath in Antigravity skills.json ($skillsJsonPath)" -ForegroundColor Green
    } else {
        Write-Host "  = Antigravity skills.json already registers $targetEntryPath." -ForegroundColor Gray
    }

    $agySkillsDir = Join-Path $agyConfigDir 'skills'
    if ((Test-Path -LiteralPath $agySkillsDir -PathType Container) -and (Test-Path -LiteralPath $SkillsSourceRoot -PathType Container)) {
        $sourceDirs = @(Get-ChildItem -LiteralPath $SkillsSourceRoot -Directory)
        foreach ($sDir in $sourceDirs) {
            $legacyLink = Join-Path $agySkillsDir $sDir.Name
            if (Test-DirPointsToSource $legacyLink $sDir.FullName) {
                Invoke-SafeDirOrLinkCleanup -TargetDir $legacyLink
                Write-Host "  -> Removed legacy Antigravity junction '$($sDir.Name)' (now loaded via skills.json)" -ForegroundColor Gray
            }
        }
    }
}

# Step 2b: Register skills in Antigravity skills.json and sync junctions for the other 4 skill roots
$skillsSourceRoot = Join-Path $TemplatesDir 'skills'
$syncedSkillCount = 0
if (Test-Path -LiteralPath $skillsSourceRoot -PathType Container) {
    Sync-AntigravitySkillsConfig -SkillsSourceRoot $skillsSourceRoot
    $skillDirs = @(Get-ChildItem -LiteralPath $skillsSourceRoot -Directory | Sort-Object Name)
    $syncedSkillCount = $skillDirs.Count
    foreach ($sRootEntry in $skillRoots.GetEnumerator()) {
        $targetHarness = $sRootEntry.Key
        $destRoot = $sRootEntry.Value
        if (-not (Test-Path -LiteralPath $destRoot)) {
            New-Item -ItemType Directory -Path $destRoot -Force | Out-Null
        }
        foreach ($sDir in $skillDirs) {
            $srcFull = $sDir.FullName
            $destSkillPath = Join-Path $destRoot $sDir.Name
            if (-not $CopyOnly -and (Test-DirPointsToSource $destSkillPath $srcFull)) {
                continue
            }
            if (-not $CopyOnly) {
                try {
                    if (Test-Path -LiteralPath $destSkillPath) {
                        Invoke-SafeDirOrLinkCleanup -TargetDir $destSkillPath
                    }
                    New-Item -ItemType Junction -Path $destSkillPath -Target $srcFull -Force | Out-Null
                    Write-Host "  -> Linked skill '$($sDir.Name)' into $targetHarness ($destSkillPath)" -ForegroundColor Green
                    continue
                } catch {
                    Write-Host "  [WARN] Junction failed for $destSkillPath; falling back to directory copy." -ForegroundColor Yellow
                }
            }
            if (Test-Path -LiteralPath $destSkillPath) {
                Invoke-SafeDirOrLinkCleanup -TargetDir $destSkillPath
            }
            Invoke-SkillFolderCopy -SourceDir $srcFull -DestDir $destSkillPath
            Write-Host "  -> Copied skill '$($sDir.Name)' into $targetHarness ($destSkillPath)" -ForegroundColor Yellow
        }
    }
    Write-Host "  = Verified $syncedSkillCount skill(s) via Antigravity skills.json + $($skillRoots.Count) junction skill directories." -ForegroundColor Gray
}

# Optional Step 2b: Sync Core Dev & Ecosystem MCPs across harnesses
if ($SyncMcps) {
    $mcpScript = Join-Path $TemplatesDir 'skills\ecosystem\scripts\sync_mcps.py'
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ((Test-Path -LiteralPath $mcpScript) -and $pyCmd) {
        Write-Host '[MCP] Syncing Core Dev & Ecosystem MCPs across detected harnesses...' -ForegroundColor Cyan
        & $pyCmd.Source $mcpScript --wire-ecosystem --clean-dead
    } else {
        Write-Host '[WARN] Skipping -SyncMcps: python or sync_mcps.py not found.' -ForegroundColor Yellow
    }
}

# Step 3: Non-interactive Git commit, rebase, and push
if (-not $NoGitPush) {
    $gitStatus = @(Invoke-Git @('status', '--porcelain'))
    if ($gitStatus.Count -gt 0) {
        $resolvedMsg = if ($CommitMessage) {
            $CommitMessage
        } else {
            Get-AutoCommitMessage -StatusLines $gitStatus -RescuedCount $rescuedPrefs.Count
        }
        Write-Host "[GIT] Committing ($resolvedMsg) and pushing to GitHub..." -ForegroundColor Yellow
        Invoke-Git @('add', '-A') | Out-Null
        Invoke-Git @('commit', '-m', $resolvedMsg) | Out-Null
        Invoke-Git @('pull', '--rebase', 'origin', 'main') | Out-Null
        Invoke-Git @('push', 'origin', 'main') | Out-Null
        Write-Host '[GIT] Successfully pushed to origin main.' -ForegroundColor Green
    } else {
        Write-Host '[GIT] Master repository working tree clean. Everything up to date.' -ForegroundColor Gray
    }
}

Write-Host "[DONE] All $($harnesses.Count) agent harnesses + $syncedSkillCount companion skill(s) + Master are in sync!" -ForegroundColor Green
