<#
.SYNOPSIS
  Exports a secret-free New-PC Restore Snapshot (manifests, custom plugins, folder AGENTS.md, winget apps).

.DESCRIPTION
  Captures non-secret local workflow state into an external backup folder (never inside .agent-framework)
  so a fresh Windows install can restore apps, custom Antigravity plugins, SharedLibraries manifest,
  ecosystem-registry.json, and folder-level AGENTS.md files. Explicitly skips ecosystem-secrets.json,
  mcp_config.json, .env files, private keys, and Top-Secret Local-Only repos.
#>
[CmdletBinding()]
param(
    [string]$OutDir = (Join-Path $env:USERPROFILE 'Documents\Agentic Harness\PC Manager'),
    [switch]$SkipWinget
)

$ErrorActionPreference = 'Stop'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Invoke-CleanFolderCopy([string]$SourceDir, [string]$DestDir) {
    if (-not (Test-Path -LiteralPath $SourceDir -PathType Container)) { return }
    if (-not (Test-Path -LiteralPath $DestDir)) {
        New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
    }
    $files = Get-ChildItem -LiteralPath $SourceDir -Recurse -File -Force
    foreach ($f in $files) {
        $rel = $f.FullName.Substring($SourceDir.Length).TrimStart('\', '/')
        if ($rel -match '(^|[\\/])(\.git|node_modules|__pycache__|\.venv|venv)([\\/]|$)') { continue }
        if ($f.Extension -in @('.pyc', '.pyo', '.key', '.pem', '.p12')) { continue }
        if ($f.Name -match '(?i)^(\.env|ecosystem-secrets\.json|mcp_config\.json)$') { continue }
        $target = Join-Path $DestDir $rel
        $parent = Split-Path -Parent $target
        if (-not (Test-Path -LiteralPath $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        Copy-Item -LiteralPath $f.FullName -Destination $target -Force
    }
}

if (-not (Test-Path -LiteralPath $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}

$manifestsDir = Join-Path $OutDir 'manifests'
$pluginsOutDir = Join-Path $OutDir 'custom-plugins'
$folderAgentsDir = Join-Path $OutDir 'folder-agents'
foreach ($d in @($manifestsDir, $pluginsOutDir, $folderAgentsDir)) {
    if (-not (Test-Path -LiteralPath $d)) {
        New-Item -ItemType Directory -Path $d -Force | Out-Null
    }
}

# 1. Ecosystem & SharedLibraries manifests (zero secrets)
$regPath = Join-Path $env:USERPROFILE '.local\share\ecosystem-registry.json'
$regObj = $null
if (Test-Path -LiteralPath $regPath) {
    Copy-Item -LiteralPath $regPath -Destination (Join-Path $manifestsDir 'ecosystem-registry.json') -Force
    Write-Host '  -> Copied ecosystem-registry.json' -ForegroundColor Green
    try {
        $regObj = ([System.IO.File]::ReadAllText($regPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
    } catch {
        $regObj = $null
    }
}

$sharedLibsPath = Join-Path $env:LOCALAPPDATA 'SharedLibraries\libraries.json'
if (Test-Path -LiteralPath $sharedLibsPath) {
    Copy-Item -LiteralPath $sharedLibsPath -Destination (Join-Path $manifestsDir 'SharedLibraries-libraries.json') -Force
    Write-Host '  -> Copied SharedLibraries libraries.json' -ForegroundColor Green
}

if ($regObj -and ($regObj.PSObject.Properties.Name -contains 'contract') -and $regObj.contract) {
    if (Test-Path -LiteralPath $regObj.contract) {
        Copy-Item -LiteralPath $regObj.contract -Destination (Join-Path $manifestsDir 'ECOSYSTEM_INTEGRATION_CONTRACT.md') -Force
        Write-Host '  -> Copied ECOSYSTEM_INTEGRATION_CONTRACT.md' -ForegroundColor Green
    }
}

# 1b. Agents Framework inventory ledgers (skills, plugins, project-types) + reinstall checklist
$fwRoot = Split-Path -Parent $PSScriptRoot
$invSrcDir = Join-Path $fwRoot 'inventory'
if (Test-Path -LiteralPath $invSrcDir -PathType Container) {
    $invOutDir = Join-Path $manifestsDir 'framework-inventory'
    Invoke-CleanFolderCopy -SourceDir $invSrcDir -DestDir $invOutDir
    Write-Host '  -> Copied Agents Framework inventory/*.json' -ForegroundColor Green

    $reinstallLines = New-Object System.Collections.Generic.List[string]
    $reinstallLines.Add('# Framework Reinstall Inventory')
    $reinstallLines.Add('')
    $reinstallLines.Add('## Marketplace Plugins (`inventory/plugins.json`)')
    $pInvPath = Join-Path $invSrcDir 'plugins.json'
    if (Test-Path -LiteralPath $pInvPath -PathType Leaf) {
        $pInv = ([System.IO.File]::ReadAllText($pInvPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
        foreach ($pl in @($pInv.plugins)) {
            if ($pl.kind -eq 'marketplace' -and $pl.status -eq 'active') {
                $mid = if ($pl.marketplace_id) { [string]$pl.marketplace_id } else { '(search marketplace by name)' }
                $reinstallLines.Add("- $($pl.id): $mid")
            }
        }
    }
    $reinstallLines.Add('')
    $reinstallLines.Add('## Vendored Third-Party Skills (`inventory/skills.json`)')
    $sInvPath = Join-Path $invSrcDir 'skills.json'
    if (Test-Path -LiteralPath $sInvPath -PathType Leaf) {
        $sInv = ([System.IO.File]::ReadAllText($sInvPath, [System.Text.Encoding]::UTF8)) | ConvertFrom-Json
        foreach ($sk in @($sInv.skills)) {
            if ($sk.kind -eq 'vendored' -and $sk.status -eq 'active') {
                $surl = if ($sk.source_url) { [string]$sk.source_url } else { '(local copy / unknown upstream)' }
                $reinstallLines.Add("- $($sk.id): $surl (license: $($sk.license))")
            }
        }
    }
    [System.IO.File]::WriteAllText((Join-Path $manifestsDir 'REINSTALL_INVENTORY.md'), (($reinstallLines -join "`n") + "`n"), $utf8NoBom)
    Write-Host '  -> Generated manifests/REINSTALL_INVENTORY.md' -ForegroundColor Green
}

# 2. Winget installed apps list
if (-not $SkipWinget) {
    $wingetCmd = Get-Command winget -ErrorAction SilentlyContinue
    if ($wingetCmd) {
        $wingetOut = Join-Path $manifestsDir 'winget-apps.json'
        & $wingetCmd.Source export -o $wingetOut --include-versions --accept-source-agreements | Out-Null
        if (Test-Path -LiteralPath $wingetOut) {
            Write-Host '  -> Exported winget-apps.json' -ForegroundColor Green
        }
    } else {
        Write-Host '  [SKIP] winget not found on PATH.' -ForegroundColor Yellow
    }
}

# 3. Custom Antigravity plugins (not backed by a marketplace reinstall)
$pluginsRoot = Join-Path $env:USERPROFILE '.gemini\config\plugins'
foreach ($pName in @('context-monitor', 'study-pentagram', 'topic-manager')) {
    $pSrc = Join-Path $pluginsRoot $pName
    if (Test-Path -LiteralPath $pSrc -PathType Container) {
        $pDest = Join-Path $pluginsOutDir $pName
        if (Test-Path -LiteralPath $pDest) { Remove-Item -LiteralPath $pDest -Recurse -Force }
        Invoke-CleanFolderCopy -SourceDir $pSrc -DestDir $pDest
        Write-Host "  -> Copied custom plugin '$pName'" -ForegroundColor Green
    }
}

# 4. Folder-level AGENTS.md from non-secret ecosystem paths (books, music, Obsidian)
if ($regObj -and ($regObj.PSObject.Properties.Name -contains 'paths') -and $regObj.paths) {
    foreach ($key in @('alexandriaBooks', 'musicLibrary', 'agenticHarness')) {
        if ($regObj.paths.PSObject.Properties.Name -contains $key) {
            $dirVal = $regObj.paths.$key
            if ($dirVal -and (Test-Path -LiteralPath (Join-Path $dirVal 'AGENTS.md'))) {
                Copy-Item -LiteralPath (Join-Path $dirVal 'AGENTS.md') -Destination (Join-Path $folderAgentsDir "$key-AGENTS.md") -Force
                Write-Host "  -> Copied AGENTS.md from $key" -ForegroundColor Green
            }
        }
    }
}

# 5. Write restore instructions
$stamp = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
$notes = @(
    '# New-PC Restore Snapshot',
    '',
    "- Generated (UTC): $stamp",
    '- Secrets excluded: ecosystem-secrets.json, mcp_config.json, .env, keys, Top-Secret Local-Only repos.',
    '',
    '## Quick Restore Steps',
    '1. Install base tools: `winget import -i manifests\winget-apps.json --accept-package-agreements --accept-source-agreements`',
    '2. Clone Agents Framework (`Mostakim2005/agent-framework`) to `%USERPROFILE%\.agent-framework` and run `.\run-sync.bat`.',
    '3. Restore `manifests\ecosystem-registry.json` -> `%USERPROFILE%\.local\share\ecosystem-registry.json`.',
    '4. Restore `custom-plugins\*` -> `%USERPROFILE%\.gemini\config\plugins\` and reinstall marketplace plugins / vendored skills listed in `manifests\REINSTALL_INVENTORY.md`.',
    '5. Restore `ecosystem-secrets.json` separately from your encrypted Kopia/CloudManager vault, then run `sync_mcps.py --wire-ecosystem`.'
) -join "`n"
[System.IO.File]::WriteAllText((Join-Path $OutDir 'RESTORE_NOTES.md'), "$notes`n", $utf8NoBom)

Write-Host "[DONE] PC restore snapshot written to $OutDir" -ForegroundColor Green
