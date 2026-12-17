<#
.SYNOPSIS
  Manifest-driven synchronization and Section 8 preference extraction across AI agent harnesses.

.DESCRIPTION
  Reads sync-manifest.json to link master AGENTS.md (SymbolicLink -> HardLink -> copy fallback)
  across all configured harnesses (Antigravity, DeepSeekHarness, OpenCode, CommandCode, Codex,
  Freebuff), incrementally sync skills (filtered by -Packs) across all skill roots, and sync
  Antigravity plugins with orphan pruning.

  Pass -Extract to generate SECTION8_REVIEW.md without modifying links or pushing to GitHub.
  Pass -DryRun to preview planned changes without writing files or pushing.
  Pass -HomeOverride <dir> to smoke-test against an isolated temp home directory.
#>
[CmdletBinding()]
param(
    [string]$TemplatesDir,
    [string]$CommitMessage,
    [string]$OutputFile,
    [string[]]$Packs = @('all'),
    [string]$HomeOverride = '',
    [switch]$Extract,
    [switch]$NoGitPush,
    [switch]$CopyOnly,
    [switch]$SyncMcps,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$env:GIT_TERMINAL_PROMPT = '0'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$targetHome = if ($HomeOverride) { $HomeOverride } else { $env:USERPROFILE }
if (-not (Test-Path -LiteralPath $targetHome)) {
    if ($DryRun) {
        Write-Host "[DRY-RUN] Would create home root: $targetHome" -ForegroundColor Cyan
    } else {
        New-Item -ItemType Directory -Path $targetHome -Force | Out-Null
    }
}

if (-not $TemplatesDir) {
    $TemplatesDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }
}
if (-not $TemplatesDir -and $env:AGENT_FRAMEWORK_HOME) {
    $TemplatesDir = $env:AGENT_FRAMEWORK_HOME
}
if (-not $TemplatesDir) {
    $prefDir = Join-Path $env:USERPROFILE '.agent-framework'
    $legacyDir = Join-Path $env:USERPROFILE '.agent-templates'
    $TemplatesDir = if (Test-Path -LiteralPath $prefDir) { $prefDir } else { $legacyDir }
}

$masterPath = (Resolve-Path -LiteralPath (Join-Path $TemplatesDir 'AGENTS.md')).Path
if (-not (Test-Path -LiteralPath $masterPath)) {
    throw "Master protocol not found: $masterPath"
}

$manifestFile = Join-Path $TemplatesDir 'sync-manifest.json'
if (-not (Test-Path -LiteralPath $manifestFile)) {
    throw "Sync manifest not found: $manifestFile"
}
$manifest = ([System.IO.File]::ReadAllText($manifestFile, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json

function Join-HomeRel([string]$BaseHome, [string]$RelPath) {
    return (Join-Path $BaseHome ($RelPath -replace '/', '\'))
}

function Resolve-PythonExe {
    $pyCmd = Get-Command py -ErrorAction SilentlyContinue
    if ($pyCmd) {
        try {
            & $pyCmd.Source -3 -c "import sys" 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                return [pscustomobject]@{ Exe = $pyCmd.Source; Args = @('-3') }
            }
        } catch { Write-Verbose "py -3 probe failed: $_" }
    }
    foreach ($name in @('python3', 'python')) {
        $candidates = @(Get-Command $name -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -and ($_.Source -notlike '*\WindowsApps\*') })
        foreach ($cand in $candidates) {
            try {
                & $cand.Source -c "import sys" 2>$null | Out-Null
                if ($LASTEXITCODE -eq 0) {
                    return [pscustomobject]@{ Exe = $cand.Source; Args = @() }
                }
            } catch { Write-Verbose "Python candidate probe failed: $_" }
        }
    }
    return $null
}

$harnesses = [ordered]@{}
$harnessConfigs = [ordered]@{}
$skillRoots = [ordered]@{}
$pluginTargets = [ordered]@{}

foreach ($prop in $manifest.harnesses.PSObject.Properties) {
    $hName = $prop.Name
    $hCfg = $prop.Value
    $hProps = $hCfg.PSObject.Properties.Name
    $hId = if (($hProps -contains 'id') -and $hCfg.id) { [string]$hCfg.id } else { $hName.ToLower() }
    $agentsMode = if (($hProps -contains 'agents_sync_mode') -and $hCfg.agents_sync_mode) { [string]$hCfg.agents_sync_mode } else { 'link' }
    $pluginMode = if (($hProps -contains 'plugin_sync_mode') -and $hCfg.plugin_sync_mode) {
        [string]$hCfg.plugin_sync_mode
    } elseif (($hProps -contains 'plugins_root') -and $hCfg.plugins_root) {
        'native'
    } elseif (($hProps -contains 'skills_root') -and $hCfg.skills_root) {
        'skills_only'
    } else {
        'none'
    }
    $readsAgentsSkills = if ($hProps -contains 'reads_agents_skills') { [bool]$hCfg.reads_agents_skills } else { $false }
    $agentsAbs = if (($hProps -contains 'agents_target') -and $hCfg.agents_target) { Join-HomeRel $targetHome $hCfg.agents_target } else { $null }
    $skillsAbs = if (($hProps -contains 'skills_root') -and $hCfg.skills_root) { Join-HomeRel $targetHome $hCfg.skills_root } else { $null }
    $pluginsAbs = if (($hProps -contains 'plugins_root') -and $hCfg.plugins_root) { Join-HomeRel $targetHome $hCfg.plugins_root } else { $null }
    $legacyCleanup = if (($hProps -contains 'legacy_skills_json_cleanup') -and $hCfg.legacy_skills_json_cleanup) { $hCfg.legacy_skills_json_cleanup } else { $null }

    if ($agentsAbs) {
        $harnesses[$hName] = $agentsAbs
    }
    $harnessConfigs[$hName] = [pscustomobject]@{
        Name = $hName
        Id = $hId
        AgentsTarget = $agentsAbs
        AgentsSyncMode = $agentsMode
        SkillsRoot = $skillsAbs
        PluginsRoot = $pluginsAbs
        PluginSyncMode = $pluginMode
        ReadsAgentsSkills = $readsAgentsSkills
        LegacySkillsJsonCleanup = $legacyCleanup
    }
    if ($skillsAbs) {
        $skillRoots[$hName] = [pscustomobject]@{
            Path = $skillsAbs
            IncludeCoreSkills = (-not $readsAgentsSkills)
            IncludePluginSkills = ($pluginMode -eq 'skills_only')
        }
    }
    if ($pluginsAbs -and ($pluginMode -eq 'native')) {
        $pluginTargets[$hName] = $pluginsAbs
    }
}
if ($manifest.PSObject.Properties.Name -contains 'extra_skill_roots' -and $manifest.extra_skill_roots) {
    foreach ($prop in $manifest.extra_skill_roots.PSObject.Properties) {
        $val = $prop.Value
        if ($val -is [string]) {
            $skillRoots[$prop.Name] = [pscustomobject]@{
                Path = Join-HomeRel $targetHome $val
                IncludeCoreSkills = $true
                IncludePluginSkills = ($prop.Name -ne 'AgentsStd')
            }
        } elseif ($val -and ($val.PSObject.Properties.Name -contains 'path') -and $val.path) {
            $incPlugins = if ($val.PSObject.Properties.Name -contains 'include_plugin_skills') { [bool]$val.include_plugin_skills } else { $false }
            $skillRoots[$prop.Name] = [pscustomobject]@{
                Path = Join-HomeRel $targetHome ([string]$val.path)
                IncludeCoreSkills = $true
                IncludePluginSkills = $incPlugins
            }
        }
    }
}

function Write-Utf8NoBomAtomic([string]$Path, [string]$Content) {
    if ($DryRun) {
        Write-Host "  [DRY-RUN] Would write $Path" -ForegroundColor Cyan
        return
    }
    $parent = Split-Path -Parent $Path
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $tmpPath = Join-Path $parent (".$([System.IO.Path]::GetFileName($Path)).$PID.$([Guid]::NewGuid().ToString('N').Substring(0,8)).tmp")
    try {
        [System.IO.File]::WriteAllText($tmpPath, $Content, $utf8NoBom)
        if (Test-Path -LiteralPath $Path) {
            [System.IO.File]::Copy($tmpPath, $Path, $true)
            Remove-Item -LiteralPath $tmpPath -Force
        } else {
            [System.IO.File]::Move($tmpPath, $Path)
        }
    } catch {
        if (Test-Path -LiteralPath $tmpPath) {
            Remove-Item -LiteralPath $tmpPath -Force -ErrorAction SilentlyContinue
        }
        throw
    }
}

function Get-TextHash([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

function Get-StringHash([string]$Text) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $bytes = $utf8NoBom.GetBytes($Text)
        $hashBytes = $sha.ComputeHash($bytes)
        return ([System.BitConverter]::ToString($hashBytes) -replace '-', '')
    } finally {
        $sha.Dispose()
    }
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
    try {
        $rawText = [System.IO.File]::ReadAllText($Path, [System.Text.Encoding]::UTF8)
        if ($rawText -match '<!-- BEGIN HARNESS OVERLAY:') {
            return 'CompiledOverlay'
        }
    } catch {
        $null = $_
    }
    return 'DetachedCopy'
}

function Test-PointsToMaster([string]$Path, [string]$MasterFullPath) {
    $kind = Get-MasterLinkKind -Path $Path -MasterFullPath $MasterFullPath
    return ($kind -eq 'SymbolicLink' -or $kind -eq 'HardLink')
}

function Invoke-SafeDirOrLinkCleanup([string]$TargetDir) {
    if (-not (Test-Path -LiteralPath $TargetDir)) { return }
    if ($DryRun) {
        Write-Host "  [DRY-RUN] Would remove $TargetDir" -ForegroundColor Cyan
        return
    }
    $item = Get-Item -LiteralPath $TargetDir -Force
    $isReparse = [bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
    if ($isReparse) {
        [System.IO.Directory]::Delete($item.FullName, $false)
    } else {
        Remove-Item -LiteralPath $item.FullName -Recurse -Force
    }
}

function Test-ExcludedRelPath([string]$RelPath, [string]$FileName) {
    if ($RelPath -match '(^|[\\/])__pycache__([\\/]|$)') { return $true }
    if ($FileName -like '*.pyc' -or $FileName -like '*.pyo' -or $FileName -like '*.tmp' -or $FileName -like '*.bak') { return $true }
    if ($FileName -like 'test_*.py' -or $FileName -like '*_test.py') { return $true }
    return $false
}

function Sync-IncrementalFolder([string]$SourceDir, [string]$DestDir) {
    $copied = 0
    $removed = 0
    if (-not (Test-Path -LiteralPath $DestDir)) {
        if (-not $DryRun) {
            New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
        }
    }

    $expectedFiles = @{}
    $srcFiles = @(Get-ChildItem -LiteralPath $SourceDir -Recurse -File)
    foreach ($f in $srcFiles) {
        $rel = $f.FullName.Substring($SourceDir.Length).TrimStart('\', '/')
        if (Test-ExcludedRelPath -RelPath $rel -FileName $f.Name) {
            continue
        }
        $expectedFiles[$rel] = $true
        $outPath = Join-Path $DestDir $rel
        $needsCopy = $true
        if (Test-Path -LiteralPath $outPath) {
            if ((Get-TextHash $f.FullName) -eq (Get-TextHash $outPath)) {
                $needsCopy = $false
            }
        }
        if ($needsCopy) {
            $copied++
            if (-not $DryRun) {
                $outParent = Split-Path -Parent $outPath
                if (-not (Test-Path -LiteralPath $outParent)) {
                    New-Item -ItemType Directory -Path $outParent -Force | Out-Null
                }
                Copy-Item -LiteralPath $f.FullName -Destination $outPath -Force
            }
        }
    }

    if (Test-Path -LiteralPath $DestDir) {
        foreach ($df in @(Get-ChildItem -LiteralPath $DestDir -Recurse -File)) {
            $dRel = $df.FullName.Substring($DestDir.Length).TrimStart('\', '/')
            if (-not $expectedFiles.ContainsKey($dRel)) {
                $removed++
                if (-not $DryRun) {
                    Remove-Item -LiteralPath $df.FullName -Force -ErrorAction SilentlyContinue
                }
            }
        }
    }
    return @{ copied = $copied; removed = $removed }
}

function Resolve-RegistryRepo($Registry, [string]$Id) {
    if (-not $Registry) { return $null }
    foreach ($section in $Registry.PSObject.Properties) {
        $val = $section.Value
        if ($val -is [pscustomobject] -and ($val.PSObject.Properties.Name -contains $Id)) {
            $item = $val.$Id
            if ($item -and ($item.PSObject.Properties.Name -contains 'repo') -and $item.repo) {
                return [string]$item.repo
            }
        }
    }
    return $null
}

function Sync-ManagedTree {
    param(
        [string]$Label,
        [System.IO.DirectoryInfo[]]$SourceDirs,
        [string]$DestRoot,
        [string]$ManifestName,
        [string]$ManifestKey
    )

    if (-not (Test-Path -LiteralPath $DestRoot) -and -not $DryRun) {
        New-Item -ItemType Directory -Path $DestRoot -Force | Out-Null
    }

    $currentNames = @($SourceDirs | ForEach-Object { $_.Name })
    $manifestPath = Join-Path $DestRoot $ManifestName
    $prevManaged = @()
    if (Test-Path -LiteralPath $manifestPath) {
        try {
            $mObj = ([System.IO.File]::ReadAllText($manifestPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
            if ($mObj -and ($mObj.PSObject.Properties.Name -contains $ManifestKey) -and $mObj.$ManifestKey) {
                $prevManaged = @($mObj.$ManifestKey)
            }
        } catch {
            $prevManaged = @()
        }
    }

    foreach ($oldName in $prevManaged) {
        if ($currentNames -notcontains $oldName) {
            $orphanPath = Join-Path $DestRoot $oldName
            if (Test-Path -LiteralPath $orphanPath) {
                Invoke-SafeDirOrLinkCleanup -TargetDir $orphanPath
                Write-Host "  [PRUNE] Removed orphaned $ManifestKey '$oldName' from $Label ($orphanPath)" -ForegroundColor Yellow
            }
        }
    }

    $totalCopied = 0
    foreach ($sDir in $SourceDirs) {
        $destItemPath = Join-Path $DestRoot $sDir.Name
        $stats = Sync-IncrementalFolder -SourceDir $sDir.FullName -DestDir $destItemPath
        $totalCopied += $stats.copied
    }

    $manifestObj = [ordered]@{
        managedBy = 'agent-framework'
    }
    $manifestObj[$ManifestKey] = $currentNames
    $manifestJson = ($manifestObj | ConvertTo-Json -Depth 4) + "`n"
    Write-Utf8NoBomAtomic -Path $manifestPath -Content $manifestJson
    return $totalCopied
}

function Get-Section8Pref([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    $lines = [System.IO.File]::ReadAllLines($Path, [System.Text.Encoding]::UTF8)
    $inSection8 = $false
    $prefs = @()
    foreach ($line in $lines) {
        if ($line -match '^##\s+(?:8\.|Live User Preferences)') {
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
                'SymbolicLink'    { 'Symlinked to Master' }
                'HardLink'        { 'HardLinked to Master' }
                'CompiledOverlay' { 'Compiled Overlay' }
                'BrokenSymlink'   { 'Broken Symlink' }
                'OtherSymlink'    { 'Symlink (Other Target)' }
                'OtherHardLink'   { 'HardLink (Other Target)' }
                'Missing'         { 'Missing' }
                default           { 'Detached Copy' }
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

    Write-Utf8NoBomAtomic -Path $OutPath -Content $sb.ToString()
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
        } elseif ($norm.StartsWith('plugins/')) {
            'plugins'
        } elseif ($norm.StartsWith('templates/')) {
            'templates'
        } elseif ($norm.StartsWith('.github/')) {
            'ci'
        } elseif ($norm.EndsWith('.ps1') -or $norm.EndsWith('.bat') -or $norm -eq 'sync-manifest.json') {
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
    $linkKind = Get-MasterLinkKind -Path $hPath -MasterFullPath $masterPath
    if ($linkKind -in @('DetachedCopy', 'CompiledOverlay', 'OtherSymlink', 'OtherHardLink')) {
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
    Write-Utf8NoBomAtomic -Path $masterPath -Content "$masterText`n$appendBlock`n"
    Write-Host "[RESCUE] Appended $($rescuedPrefs.Count) preference(s) into Master AGENTS.md Section 8." -ForegroundColor Green
}

$masterContent = [System.IO.File]::ReadAllText($masterPath, [System.Text.Encoding]::UTF8)
$masterHash = Get-TextHash $masterPath
$copyFallbackHit = $false

# Step 2: Ensure every harness AGENTS.md is linked (or compiled with its overlay)
foreach ($entry in $harnessConfigs.GetEnumerator()) {
    $hName = $entry.Key
    $hCfg = $entry.Value
    $hPath = $hCfg.AgentsTarget
    if (-not $hPath) { continue }
    $hDir = Split-Path -Parent $hPath
    if (-not (Test-Path -LiteralPath $hDir) -and -not $DryRun) {
        New-Item -ItemType Directory -Path $hDir -Force | Out-Null
    }

    $linkKind = Get-MasterLinkKind -Path $hPath -MasterFullPath $masterPath

    if (-not $CopyOnly -and ($linkKind -eq 'SymbolicLink' -or $linkKind -eq 'HardLink')) {
        Write-Host "  = $hName AGENTS.md is linked ($linkKind) to Master." -ForegroundColor Gray
        continue
    }

    if (-not $CopyOnly) {
        if ($DryRun) {
            Write-Host "  [DRY-RUN] Would link $hName AGENTS.md ($hPath -> Master)" -ForegroundColor Cyan
            continue
        }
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

    if ($linkKind -in @('SymbolicLink', 'HardLink', 'OtherSymlink', 'OtherHardLink', 'BrokenSymlink') -and -not $DryRun) {
        Remove-Item -LiteralPath $hPath -Force
    }
    $currentHash = Get-TextHash $hPath
    if ($currentHash -ne $masterHash) {
        Write-Utf8NoBomAtomic -Path $hPath -Content $masterContent
        Write-Host "  -> Copied Master to $hName ($hPath)" -ForegroundColor Yellow
    } else {
        Write-Host "  = $hName copy is in sync." -ForegroundColor Gray
    }
}

if ($copyFallbackHit) {
    Write-Host '[TIP] SymbolicLink and HardLink both failed (cross-volume or permissions). Used safe file copy instead.' -ForegroundColor Yellow
}

function Invoke-LegacySkillsJsonCleanup([string]$SkillsJsonPath, [string[]]$RemoveEntries) {
    if (-not $SkillsJsonPath -or -not (Test-Path -LiteralPath $SkillsJsonPath)) { return }
    if (-not $RemoveEntries -or $RemoveEntries.Count -eq 0) { return }

    $rawJson = [System.IO.File]::ReadAllText($SkillsJsonPath, [System.Text.Encoding]::UTF8).Trim()
    if (-not $rawJson) { return }

    try {
        $configObj = $rawJson | ConvertFrom-Json
    } catch {
        return
    }
    if (-not $configObj -or -not ($configObj.PSObject.Properties.Name -contains 'entries') -or -not $configObj.entries) {
        return
    }

    $keptEntries = @()
    $removed = $false
    foreach ($e in @($configObj.entries)) {
        if ($e.path -and ($RemoveEntries -contains [string]$e.path)) {
            $removed = $true
        } else {
            $keptEntries += $e
        }
    }

    if ($removed) {
        $outObj = [ordered]@{}
        if ($configObj.PSObject.Properties.Name -contains 'inherits' -and $configObj.inherits) {
            $outObj['inherits'] = @($configObj.inherits)
        }
        $outObj['entries'] = @($keptEntries)
        $jsonText = ($outObj | ConvertTo-Json -Depth 6) + "`n"
        Write-Utf8NoBomAtomic -Path $SkillsJsonPath -Content $jsonText
        Write-Host "  -> Removed legacy skill entry from $SkillsJsonPath" -ForegroundColor Gray
    }
}

# Resolve active skill & plugin packs from inventory/skills.json
$normalizedPacks = @($Packs | ForEach-Object { $_.Split(',') } | ForEach-Object { $_.Trim().ToLower() } | Where-Object { $_ })
$syncAllPacks = ($normalizedPacks.Count -eq 0 -or ($normalizedPacks -contains 'all'))
$allowedSkillNames = New-Object System.Collections.Generic.HashSet[string] ([System.StringComparer]::OrdinalIgnoreCase)
$includePlugins = $syncAllPacks -or ($normalizedPacks -contains 'plugins')

$skillsInvPath = Join-Path $TemplatesDir 'inventory\skills.json'
if (-not $syncAllPacks -and (Test-Path -LiteralPath $skillsInvPath -PathType Leaf)) {
    $skillsInv = ([System.IO.File]::ReadAllText($skillsInvPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
    foreach ($sEntry in @($skillsInv.skills)) {
        if ($sEntry.status -eq 'active' -and $sEntry.pack -and ($normalizedPacks -contains ([string]$sEntry.pack).ToLower())) {
            [void]$allowedSkillNames.Add([string]$sEntry.id)
        }
    }
}

# Step 2b: Sync skills across all configured skill roots (only dirs with SKILL.md)
function Invoke-RetireSkillRoot([string]$DestRoot) {
    $mPath = Join-Path $DestRoot '.agent-framework-managed.json'
    if (-not (Test-Path -LiteralPath $mPath -PathType Leaf)) { return }
    try {
        $mObj = ([System.IO.File]::ReadAllText($mPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
        foreach ($oldName in @($mObj.skills)) {
            $orphanPath = Join-Path $DestRoot $oldName
            if (Test-Path -LiteralPath $orphanPath) {
                Invoke-SafeDirOrLinkCleanup -TargetDir $orphanPath
                Write-Host "  [RETIRE] Removed managed skill '$oldName' from $DestRoot" -ForegroundColor Yellow
            }
        }
        if (-not $DryRun) {
            Remove-Item -LiteralPath $mPath -Force -ErrorAction SilentlyContinue
        } else {
            Write-Host "  [DRY-RUN] Would remove $mPath" -ForegroundColor Cyan
        }
    } catch {
        Write-Warning "Failed to retire skill root $DestRoot : $($_.Exception.Message)"
    }
}

if ($manifest.PSObject.Properties.Name -contains 'retired_skill_roots' -and $manifest.retired_skill_roots) {
    foreach ($retRel in @($manifest.retired_skill_roots)) {
        if ($retRel) {
            Invoke-RetireSkillRoot -DestRoot (Join-HomeRel $targetHome ([string]$retRel))
        }
    }
}

$skillsSourceRoot = Join-Path $TemplatesDir 'skills'
$vendorSkillsRoot = Join-Path $TemplatesDir 'vendor\skills'
$pluginsSourceRoot = Join-Path $TemplatesDir 'plugins'
$baseSkillDirs = @()
if (Test-Path -LiteralPath $skillsSourceRoot -PathType Container) {
    $allBase = @(Get-ChildItem -LiteralPath $skillsSourceRoot -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') -PathType Leaf } | Sort-Object Name)
    $baseSkillDirs = if ($syncAllPacks) { $allBase } else { @($allBase | Where-Object { $allowedSkillNames.Contains($_.Name) }) }
}
$vendorSkillDirs = @()
if (Test-Path -LiteralPath $vendorSkillsRoot -PathType Container) {
    $allVendor = @(Get-ChildItem -LiteralPath $vendorSkillsRoot -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') -PathType Leaf } | Sort-Object Name)
    $vendorSkillDirs = if ($syncAllPacks -or ($normalizedPacks -contains 'vendored')) { $allVendor } else { @($allVendor | Where-Object { $allowedSkillNames.Contains($_.Name) }) }
}
$coreAndVendorDirs = @($baseSkillDirs + $vendorSkillDirs)
$pluginDirs = @()
$pluginSkillDirs = @()
if ($includePlugins -and (Test-Path -LiteralPath $pluginsSourceRoot -PathType Container)) {
    $pluginDirs = @(Get-ChildItem -LiteralPath $pluginsSourceRoot -Directory | Sort-Object Name)
    foreach ($pDir in $pluginDirs) {
        $pSkillsRoot = Join-Path $pDir.FullName 'skills'
        if (Test-Path -LiteralPath $pSkillsRoot -PathType Container) {
            $pluginSkillDirs += @(Get-ChildItem -LiteralPath $pSkillsRoot -Directory | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') -PathType Leaf } | Sort-Object Name)
        }
    }
}

$syncedSkillCount = $coreAndVendorDirs.Count
if ($coreAndVendorDirs.Count -gt 0 -or $pluginSkillDirs.Count -gt 0) {
    foreach ($hEntry in $harnessConfigs.GetEnumerator()) {
        $lc = $hEntry.Value.LegacySkillsJsonCleanup
        if ($lc -and ($lc.PSObject.Properties.Name -contains 'path') -and $lc.path) {
            $lcPath = Join-HomeRel $targetHome ([string]$lc.path)
            $lcEntries = @($lc.remove_entries | ForEach-Object { [string]$_ })
            Invoke-LegacySkillsJsonCleanup -SkillsJsonPath $lcPath -RemoveEntries $lcEntries
        }
    }
    $copiedTotal = 0
    foreach ($sRootEntry in $skillRoots.GetEnumerator()) {
        $targetHarness = $sRootEntry.Key
        $sRootMeta = $sRootEntry.Value
        $destRoot = $sRootMeta.Path
        $targetSkills = @()
        if ($sRootMeta.IncludeCoreSkills) { $targetSkills += $coreAndVendorDirs }
        if ($sRootMeta.IncludePluginSkills) { $targetSkills += $pluginSkillDirs }
        $copiedTotal += Sync-ManagedTree -Label $targetHarness -SourceDirs $targetSkills -DestRoot $destRoot -ManifestName '.agent-framework-managed.json' -ManifestKey 'skills'
        $legacySkillManifest = Join-Path $destRoot '.agent-templates-managed.json'
        if ((Test-Path -LiteralPath $legacySkillManifest) -and -not $DryRun) {
            Remove-Item -LiteralPath $legacySkillManifest -Force -ErrorAction SilentlyContinue
        }
    }
    Write-Host "  = Verified $syncedSkillCount core+vendored skill(s) + $($pluginSkillDirs.Count) plugin skill(s) across $($skillRoots.Count) skill root(s) ($copiedTotal file(s) updated)." -ForegroundColor Gray
}

# Step 2b-project: Distribute project-type skills from project-skills/ into registered repos by projectTypes
$projectTypesPath = Join-Path $TemplatesDir 'inventory\project-types.json'
$projectSkillsRoot = Join-Path $TemplatesDir 'project-skills'
if ((Test-Path -LiteralPath $projectTypesPath -PathType Leaf) -and (Test-Path -LiteralPath $projectSkillsRoot -PathType Container)) {
    $ptObj = ([System.IO.File]::ReadAllText($projectTypesPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
    $registryObj = $null
    $registryPath = Join-Path $targetHome '.local\share\ecosystem-registry.json'
    if (Test-Path -LiteralPath $registryPath -PathType Leaf) {
        try {
            $registryObj = ([System.IO.File]::ReadAllText($registryPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
        } catch {
            Write-Warning "Failed to read ecosystem-registry.json at $registryPath : $($_.Exception.Message)"
        }
    }
    if ($registryObj -and $ptObj -and $ptObj.types) {
        $repoSkillMap = @{}
        foreach ($sec in $registryObj.PSObject.Properties) {
            $secVal = $sec.Value
            if (-not ($secVal -is [pscustomobject])) { continue }
            foreach ($entryProp in $secVal.PSObject.Properties) {
                $item = $entryProp.Value
                if (-not ($item -is [pscustomobject])) { continue }
                $itemProps = $item.PSObject.Properties.Name
                if (($itemProps -notcontains 'projectTypes') -or -not $item.projectTypes) { continue }
                if (($itemProps -notcontains 'repo') -or -not $item.repo) { continue }
                $repoPath = [string]$item.repo
                if (-not (Test-Path -LiteralPath $repoPath -PathType Container)) {
                    Write-Host "  [SKIP] Project-type sync for '$($entryProp.Name)': repo not found ($repoPath)" -ForegroundColor Yellow
                    continue
                }
                foreach ($ptName in @($item.projectTypes)) {
                    if (-not ($ptObj.types.PSObject.Properties.Name -contains $ptName)) { continue }
                    foreach ($skName in @($ptObj.types.$ptName.skills)) {
                        $srcDir = Get-Item -LiteralPath (Join-Path $projectSkillsRoot $skName) -ErrorAction SilentlyContinue
                        if (-not $srcDir -or -not (Test-Path -LiteralPath (Join-Path $srcDir.FullName 'SKILL.md') -PathType Leaf)) {
                            Write-Host "  [SKIP] Project skill '$skName' not found in $projectSkillsRoot" -ForegroundColor Yellow
                            continue
                        }
                        if (-not $repoSkillMap.ContainsKey($repoPath)) {
                            $repoSkillMap[$repoPath] = New-Object System.Collections.ArrayList
                        }
                        if (-not (@($repoSkillMap[$repoPath] | ForEach-Object { $_.Name }) -contains $srcDir.Name)) {
                            [void]$repoSkillMap[$repoPath].Add($srcDir)
                        }
                    }
                }
            }
        }
        foreach ($rEntry in $repoSkillMap.GetEnumerator()) {
            $rPath = $rEntry.Key
            $rDirs = [System.IO.DirectoryInfo[]]@($rEntry.Value)
            $rDest = Join-Path $rPath '.agents\skills'
            $rCopied = Sync-ManagedTree -Label "project:$rPath" -SourceDirs $rDirs -DestRoot $rDest -ManifestName '.agent-framework-managed.json' -ManifestKey 'skills'
            $rNames = ($rDirs | ForEach-Object { $_.Name }) -join ', '
            Write-Host "  [PROJECT] $rPath <- $rNames ($rCopied file(s) copied)" -ForegroundColor Gray
        }
    }
}

# Step 2c: Sync native plugins from plugins/* into plugin-capable harnesses with orphan pruning
foreach ($pTargetEntry in $pluginTargets.GetEnumerator()) {
    $pLabel = $pTargetEntry.Key
    $pDestRoot = $pTargetEntry.Value
    if ($pluginDirs.Count -gt 0 -or (Test-Path -LiteralPath (Join-Path $pDestRoot '.agent-framework-plugins-managed.json'))) {
        $pCopied = Sync-ManagedTree -Label $pLabel -SourceDirs $pluginDirs -DestRoot $pDestRoot -ManifestName '.agent-framework-plugins-managed.json' -ManifestKey 'plugins'
        $legacyPluginManifest = Join-Path $pDestRoot '.agent-templates-plugins-managed.json'
        if ((Test-Path -LiteralPath $legacyPluginManifest) -and -not $DryRun) {
            Remove-Item -LiteralPath $legacyPluginManifest -Force -ErrorAction SilentlyContinue
        }
        Write-Host "  = Verified $($pluginDirs.Count) plugin(s) synced to $pLabel ($pDestRoot; $pCopied file(s) updated)." -ForegroundColor Gray
    }
}

# Optional Step 2d: Sync Core Dev & Ecosystem MCPs across harnesses
if ($SyncMcps) {
    $mcpScript = Join-Path $TemplatesDir 'skills\ecosystem\scripts\sync_mcps.py'
    $pyInfo = Resolve-PythonExe
    if ((Test-Path -LiteralPath $mcpScript) -and $pyInfo) {
        if ($DryRun) {
            Write-Host '[DRY-RUN] Would run sync_mcps.py --wire-ecosystem --clean-dead' -ForegroundColor Cyan
        } else {
            Write-Host '[MCP] Syncing Core Dev & Ecosystem MCPs across detected harnesses...' -ForegroundColor Cyan
            & $pyInfo.Exe @($pyInfo.Args) $mcpScript --wire-ecosystem --clean-dead
            if ($LASTEXITCODE -ne 0) {
                throw "sync_mcps.py failed with exit code $LASTEXITCODE"
            }
        }
    } else {
        Write-Host '[WARN] Skipping -SyncMcps: working Python 3 or sync_mcps.py not found.' -ForegroundColor Yellow
    }
}

# Step 2e: Refresh cross-repo doc-graph.json and incrementally sync changed docs to RAG Manager (non-blocking)
if (-not $DryRun -and -not $HomeOverride) {
    $docGraphScript = Join-Path $TemplatesDir 'skills\repo-sync\scripts\doc_graph.py'
    $pyInfo2 = Resolve-PythonExe
    if ((Test-Path -LiteralPath $docGraphScript) -and $pyInfo2) {
        try {
            & $pyInfo2.Exe @($pyInfo2.Args) $docGraphScript index | Out-Null
            & $pyInfo2.Exe @($pyInfo2.Args) $docGraphScript sync-rag | Out-Null
        } catch {
            Write-Host '[WARN] Doc-graph / RAG sync skipped (non-fatal).' -ForegroundColor Yellow
        }
    }
}

# Step 2f: Deploy lifecycle hooks per harness manifest (merge by top-level named key)
foreach ($prop in $manifest.harnesses.PSObject.Properties) {
    $hName = $prop.Name
    $hCfg = $prop.Value
    if (-not ($hCfg.PSObject.Properties.Name -contains 'hooks') -or -not $hCfg.hooks) { continue }
    $hFmt = [string]$hCfg.hooks.format
    $hRel = [string]$hCfg.hooks.path
    if ($hFmt -eq 'antigravity_json' -and $hRel) {
        $srcHooks = Join-Path $TemplatesDir 'hooks\antigravity.hooks.json'
        if (-not (Test-Path -LiteralPath $srcHooks -PathType Leaf)) { continue }
        $destHooks = Join-HomeRel $targetHome $hRel
        $srcObj = ([System.IO.File]::ReadAllText($srcHooks, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
        $merged = [ordered]@{}
        if (Test-Path -LiteralPath $destHooks -PathType Leaf) {
            try {
                $existingObj = ([System.IO.File]::ReadAllText($destHooks, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
                foreach ($ep in $existingObj.PSObject.Properties) {
                    $merged[$ep.Name] = $ep.Value
                }
            } catch { Write-Verbose "Existing hooks.json parse skipped: $_" }
        }
        foreach ($sp in $srcObj.PSObject.Properties) {
            $merged[$sp.Name] = $sp.Value
        }
        $mergedJson = ($merged | ConvertTo-Json -Depth 10) + "`n"
        $destParent = Split-Path -Parent $destHooks
        if (-not (Test-Path -LiteralPath $destParent) -and -not $DryRun) {
            New-Item -ItemType Directory -Path $destParent -Force | Out-Null
        }
        Write-Utf8NoBomAtomic -Path $destHooks -Content $mergedJson
        Write-Host "  = Synced lifecycle hooks for $hName ($destHooks)." -ForegroundColor Gray
    }
}

# Step 3: Non-interactive Git commit, rebase, and push
if (-not $NoGitPush -and -not $DryRun) {
    $gitStatus = @(Invoke-Git @('status', '--porcelain'))
    if ($gitStatus.Count -gt 0) {
        $blocked = @($gitStatus | Where-Object {
            $_ -match '(?i)(?:^|\s|[\\/])(TEMP_[^\\/]*\.md|HANDOVER\.md|\.env(?:\.[^\\/\s]+)?|CLAUDE\.md|\.claude)(?:"|\s|/|$)'
        })
        if ($blocked.Count -gt 0) {
            throw "Refusing to auto-commit disposable, secret, or blocked file(s):`n$($blocked -join "`n")"
        }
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

$donePrefix = if ($DryRun) { '[DRY-RUN DONE]' } else { '[DONE]' }
Write-Host "$donePrefix All $($harnesses.Count) agent harnesses + $syncedSkillCount companion skill(s) + Master are in sync!" -ForegroundColor Green
