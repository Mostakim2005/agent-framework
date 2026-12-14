<#
.SYNOPSIS
  Read-only Windows storage audit helper for the free-up-storage skill.
.DESCRIPTION
  Inspects drives, elevation, WizTree availability/CSV exports, *-updater and
  multi-version app leftovers, dev caches, pip wheel safety, Temp (>24h vs <24h),
  %USERPROFILE% dot-folders (tagged [PROTECTED] vs [INSPECT]), .gemini clones and
  chat-pruning estimates, duplicate Uninstall entries, Downloads/Desktop, E:\,
  ProgramData, C:\ root clutter, Windows Update/Delivery Optimization, and
  auto-generates a copy-paste Administrator PowerShell block for safe Admin items.
#>
param(
    [string]$WizTreeCsv = '',
    [int]$KeepOutsideChats = 10,
    [switch]$RunWizTree
)

$ErrorActionPreference = 'SilentlyContinue'

function Get-DirMB {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return 0 }
    $item = Get-Item -LiteralPath $Path -Force
    if (-not $item) { return 0 }
    if (-not $item.PSIsContainer) { return [math]::Round(($item.Length / 1MB), 2) }
    $sum = (Get-ChildItem -LiteralPath $Path -Recurse -Force -File | Measure-Object Length -Sum).Sum
    if ($null -eq $sum) { return 0 }
    return [math]::Round(($sum / 1MB), 2)
}

function Get-PathLinkType {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return 'Missing' }
    $lt = (Get-Item -LiteralPath $Path -Force).LinkType
    if ($lt) { return [string]$lt }
    return 'None'
}

function Get-WizTreeExe {
    $candidates = @(
        'C:\Program Files\WizTree\WizTree64.exe',
        'C:\Program Files\WizTree\WizTree.exe',
        'C:\Program Files (x86)\WizTree\WizTree64.exe',
        'C:\Program Files (x86)\WizTree\WizTree.exe',
        "$env:LOCALAPPDATA\Programs\WizTree\WizTree64.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) { return $c }
    }
    return ''
}

$protectedUserDirs = @{
    '.serena'        = 'PROTECTED (Active LSP servers & memories)'
    '.ollama'        = 'PROTECTED (Local LLM / embedding models)'
    '.dsh'           = 'PROTECTED (DeepSeek Harness credentials & runtime)'
    '.android'       = 'PROTECTED (Release keystores, adbkey & android-cli)'
    '.cli-hub'       = 'PROTECTED (Ecosystem CLI Hub)'
    '.cli-proxy-api' = 'PROTECTED (Ecosystem CLI Proxy API)'
    '.local'         = 'PROTECTED (Local bins, ecosystem-registry.json)'
    '.stacher'       = 'PROTECTED (Live yt-dlp/ffmpeg/ffprobe/deno & subscriptions)'
}

$wizTreeExe = Get-WizTreeExe
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

Write-Output '=== 1. DRIVES, ELEVATION & WIZTREE ==='
(Get-PSDrive -PSProvider FileSystem | Select-Object Name,
    @{N='UsedGB';E={[math]::Round($_.Used/1GB, 2)}},
    @{N='FreeGB';E={[math]::Round($_.Free/1GB, 2)}} | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output
Write-Output ("IsAdmin={0} | WizTreeExe={1}" -f $isAdmin, $(if($wizTreeExe){$wizTreeExe}else{'NotFound'}))

if ($RunWizTree -and $isAdmin -and $wizTreeExe -and -not $WizTreeCsv) {
    $autoCsv = Join-Path $env:TEMP ("wiztree-c-{0}.csv" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))
    Start-Process -FilePath $wizTreeExe -ArgumentList "`"C:\`" /export=`"$autoCsv`" /admin=1 /exportfiles=0 /sortby=2" -Wait -NoNewWindow
    if (Test-Path -LiteralPath $autoCsv) { $WizTreeCsv = $autoCsv }
}

if ($WizTreeCsv -and (Test-Path -LiteralPath $WizTreeCsv)) {
    Write-Output "`n=== 1B. WIZTREE CSV TOP FOLDERS (>100 MB, BLOCKLIST FILTERED) ==="
    $blockPattern = '\\Windows\\WinSxS\\|\\Windows\\Installer\\|\\ProgramData\\Package Cache\\|\\SharedLibraries\\|\\\.serena\\|\\\.ollama\\|\\\.dsh\\|\\\.android\\|\\\.stacher\\|\\\.cli-hub\\|\\\.cli-proxy-api\\'
    $lines = Get-Content -LiteralPath $WizTreeCsv | Where-Object { $_ -and ($_ -notmatch '^Allocated|^File Name') }
    $parsed = foreach ($ln in $lines) {
        $cols = $ln -split ','
        if ($cols.Count -ge 2) {
            $p = $cols[0].Trim('"')
            $sz = 0L
            if ([int64]::TryParse($cols[1].Trim('"'), [ref]$sz) -and $sz -ge 100MB -and $p -notmatch $blockPattern) {
                [pscustomobject]@{ SizeMB=[math]::Round($sz/1MB, 1); Path=$p }
            }
        }
    }
    ($parsed | Sort-Object SizeMB -Descending | Select-Object -First 25 | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output
}

Write-Output "`n=== 2. *-UPDATER, MULTI-VERSION LEFTOVERS & EMPTY PROGRAM DIRS ==="
$updaters = Get-ChildItem "$env:LOCALAPPDATA" -Directory -Force | Where-Object { $_.Name -like '*updater*' } | ForEach-Object {
    [pscustomobject]@{ Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LinkType=(Get-PathLinkType $_.FullName); LastWrite=$_.LastWriteTime }
} | Sort-Object SizeMB -Descending
if ($updaters) { ($updaters | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output } else { Write-Output 'None found.' }

$geminiDir = "$env:LOCALAPPDATA\Google\Gemini"
if (Test-Path -LiteralPath $geminiDir) {
    $appVers = @(Get-ChildItem $geminiDir -Directory -Filter 'app-*' -Force | Sort-Object LastWriteTime -Descending)
    if ($appVers.Count -gt 1) {
        Write-Output 'Multi-version Google\Gemini folders:'
        foreach ($av in $appVers) {
            Write-Output ("  {0} | SizeMB={1} | LastWrite={2}" -f $av.Name, (Get-DirMB $av.FullName), $av.LastWriteTime)
        }
    }
}

$emptyProgs = Get-ChildItem "$env:LOCALAPPDATA\Programs" -Directory -Force | Where-Object {
    -not $_.LinkType -and $_.Name -ne 'Common' -and ((Get-ChildItem $_.FullName -Recurse -Force | Measure-Object).Count -eq 0)
}
foreach ($ep in $emptyProgs) {
    Write-Output ("EmptyProgramDir: {0}" -f $ep.FullName)
}

Write-Output "`n=== 3. PACKAGE & DEV CACHES ==="
$devTargets = @(
    "$env:LOCALAPPDATA\npm-cache",
    "$env:LOCALAPPDATA\npm-cache\_npx",
    "$env:LOCALAPPDATA\pip\cache",
    "$env:LOCALAPPDATA\uv\cache",
    "$env:APPDATA\uv",
    "$env:LOCALAPPDATA\go-build",
    "$env:USERPROFILE\.nuget\packages",
    "$env:USERPROFILE\.gradle",
    "$env:LOCALAPPDATA\Package Cache"
)
foreach ($d in $devTargets) {
    if (Test-Path -LiteralPath $d) {
        Write-Output ("{0} | SizeMB={1} | LinkType={2}" -f $d, (Get-DirMB $d), (Get-PathLinkType $d))
    }
}
$pipInfo = (pip cache info 2>$null | Out-String)
if ($pipInfo -match 'Number of locally built wheels:\s*(\d+)') {
    Write-Output ("pip local wheels count: {0}" -f $Matches[1])
}
$gradleParts = @(Get-ChildItem "$env:USERPROFILE\.gradle" -Recurse -Force -File -Filter '*.part' 2>$null)
if ($gradleParts.Count -gt 0) {
    Write-Output ("Gradle aborted .part files: {0}" -f $gradleParts.Count)
}

Write-Output "`n=== 4. TEMP (>24h vs <24h) & DIAGNOSTIC CACHES ==="
$cutoff = (Get-Date).AddHours(-24)
$recentMB = 0; $oldMB = 0
Get-ChildItem "$env:LOCALAPPDATA\Temp" -Force | ForEach-Object {
    $mb = Get-DirMB $_.FullName
    if ($_.LastWriteTime -gt $cutoff) { $recentMB += $mb } else { $oldMB += $mb }
}
Write-Output ("Temp Recent (<24h): {0:N2} MB | Eligible (>24h): {1:N2} MB" -f $recentMB, $oldMB)
foreach ($diag in @(
    "$env:LOCALAPPDATA\CrashDumps",
    "$env:LOCALAPPDATA\Microsoft\Windows\WER",
    "$env:LOCALAPPDATA\D3DSCache"
)) {
    if (Test-Path -LiteralPath $diag) {
        Write-Output ("{0} | SizeMB={1}" -f $diag, (Get-DirMB $diag))
    }
}
$cbsDirs = Get-ChildItem "$env:LOCALAPPDATA\Packages" -Directory -Filter 'MicrosoftWindows.Client.CBS_*' -Force
foreach ($cd in $cbsDirs) {
    $acTemp = Join-Path $cd.FullName 'AC\Temp'
    if (Test-Path -LiteralPath $acTemp) {
        Write-Output ("CBS Temp ({0}): {1} MB" -f $cd.Name, (Get-DirMB $acTemp))
    }
}

Write-Output "`n=== 5. TOP APPDATA, USERPROFILE DOT-FOLDERS & PROGRAMS (>100 MB) ==="
$localTop = Get-ChildItem "$env:LOCALAPPDATA" -Directory -Force | Where-Object { -not $_.LinkType } | ForEach-Object {
    [pscustomobject]@{ Scope='Local'; Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LastWrite=$_.LastWriteTime }
} | Where-Object { $_.SizeMB -ge 100 } | Sort-Object SizeMB -Descending | Select-Object -First 20
($localTop | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output

$roamTop = Get-ChildItem "$env:APPDATA" -Directory -Force | Where-Object { -not $_.LinkType } | ForEach-Object {
    [pscustomobject]@{ Scope='Roaming'; Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LastWrite=$_.LastWriteTime }
} | Where-Object { $_.SizeMB -ge 100 } | Sort-Object SizeMB -Descending | Select-Object -First 15
($roamTop | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output

$userTop = Get-ChildItem "$env:USERPROFILE" -Directory -Force | Where-Object {
    -not $_.LinkType -and $_.Name -notin @('AppData','Documents','Videos','Music','Pictures')
} | ForEach-Object {
    $mb = Get-DirMB $_.FullName
    if ($mb -ge 100) {
        $status = if ($protectedUserDirs.ContainsKey($_.Name)) { $protectedUserDirs[$_.Name] } else { 'INSPECT' }
        [pscustomobject]@{ Folder=$_.Name; SizeMB=$mb; Status=$status }
    }
} | Sort-Object SizeMB -Descending
if ($userTop) { ($userTop | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output }

if (Test-Path "$env:USERPROFILE\.stacher") {
    $stacherArchives = Get-ChildItem "$env:USERPROFILE\.stacher" -Force | Where-Object { $_.Name -like '*.zip' -or $_.Name -like 'ffmpeg-master-*' }
    foreach ($sa in $stacherArchives) {
        Write-Output ("Stacher leftover candidate: {0} | SizeMB={1}" -f $sa.Name, (Get-DirMB $sa.FullName))
    }
}

Write-Output "`n=== 6. .GEMINI BREAKDOWN & PRUNE ESTIMATE ==="
$geminiRoot = "$env:USERPROFILE\.gemini"
if (Test-Path -LiteralPath $geminiRoot) {
    (Get-ChildItem $geminiRoot -Force | ForEach-Object {
        [pscustomobject]@{ Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LinkType=(Get-PathLinkType $_.FullName); LastWrite=$_.LastWriteTime }
    } | Sort-Object SizeMB -Descending | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output

    $pyExe = $null
    $pyArgs = @('-')
    $corePy = Get-ChildItem "$env:LOCALAPPDATA\Python\pythoncore-*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
    if ($corePy) {
        $pyExe = $corePy.FullName
    } else {
        $nonStorePy = Get-Command python -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\python.exe' } | Select-Object -First 1
        if ($nonStorePy) { $pyExe = $nonStorePy.Source }
        elseif (Get-Command uv -ErrorAction SilentlyContinue) { $pyExe = 'uv'; $pyArgs = @('run','--no-project','python','-') }
    }
    if ($pyExe -and (Test-Path "$geminiRoot\antigravity\conversation_summaries.db")) {
        $pyCode = @"
import os, sqlite3, glob
base = os.path.expanduser(r'~\.gemini\antigravity')
db = os.path.join(base, 'conversation_summaries.db')
ann = os.path.join(base, 'annotations')
pinned = set()
for p in glob.glob(os.path.join(ann, '*.pbtxt')):
    txt = open(p, encoding='utf-8', errors='ignore').read()
    if 'pinned: true' in txt or 'pinned:true' in txt:
        pinned.add(os.path.splitext(os.path.basename(p))[0])
conn = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
rows = conn.execute('SELECT conversation_id, project_id, last_modified_time FROM conversation_summaries').fetchall()
conn.close()
by_proj, outside = {}, []
for cid, pid, mt in rows:
    if pid and pid != 'outside-of-project': by_proj.setdefault(pid, []).append((mt or '', cid))
    else: outside.append((mt or '', cid))
keep = pinned | {max(v)[1] for v in by_proj.values()} | {c for _, c in sorted(outside, reverse=True)[:$KeepOutsideChats]}
brain, conv = os.path.join(base, 'brain'), os.path.join(base, 'conversations')
ids = set([n for n in os.listdir(brain) if n != 'tempmediaStorage']) if os.path.isdir(brain) else set()
if os.path.isdir(conv):
    for n in os.listdir(conv):
        for ext in ('.db', '.pb', '.db-wal', '.db-shm'):
            if n.endswith(ext): ids.add(n[:-len(ext)]); break
def sz(p):
    if not os.path.exists(p): return 0
    if os.path.isfile(p): return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs)
prune = ids - keep
pb = sum(sz(os.path.join(brain, c)) + sum(sz(os.path.join(conv, c + e)) for e in ('.db','.pb','.db-wal','.db-shm')) for c in prune)
print(f'PruneEstimate(keep_outside=$KeepOutsideChats): total={len(ids)}, keep_min={len(ids & keep)}, prunable={len(prune)} ({pb/1048576:.1f} MB)')
"@
        $pyCode | & $pyExe @pyArgs 2>$null
    }
}

Write-Output "`n=== 7. DUPLICATE INSTALLED APP NAMES ==="
$regPaths = @(
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
)
Get-ItemProperty $regPaths | Where-Object { $_.DisplayName } | Group-Object DisplayName | Where-Object { $_.Count -gt 1 } | ForEach-Object {
    $vers = ($_.Group | ForEach-Object { "$($_.DisplayVersion) [$($_.PSParentPath -replace '.*\\','')]" }) -join '; '
    Write-Output "$($_.Name) ($($_.Count)x) -> $vers"
}

Write-Output "`n=== 8. LARGE FILES IN DOWNLOADS/DESKTOP (>25 MB) & OTHER DRIVES ==="
foreach ($u in @("$env:USERPROFILE\Downloads", "$env:USERPROFILE\Desktop")) {
    if (-not (Test-Path -LiteralPath $u)) { continue }
    $big = @(Get-ChildItem $u -Recurse -File -Force | Where-Object { $_.Length -ge 25MB } | ForEach-Object {
        [pscustomobject]@{ SizeMB=[math]::Round($_.Length/1MB, 1); LastWrite=$_.LastWriteTime; File=$_.FullName }
    } | Sort-Object SizeMB -Descending)
    if ($big.Count -gt 0) { ($big | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output }
}
foreach ($drv in (Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Name -ne 'C' -and (Test-Path "$($_.Name):\") })) {
    Write-Output ("--- Drive {0}:\ Top Folders (>100 MB) ---" -f $drv.Name)
    $drvTop = Get-ChildItem "$($drv.Name):\" -Force | ForEach-Object {
        $mb = Get-DirMB $_.FullName
        if ($mb -ge 100) { [pscustomobject]@{ Path=$_.FullName; LinkType=(Get-PathLinkType $_.FullName); SizeMB=$mb } }
    } | Sort-Object SizeMB -Descending
    if ($drvTop) { ($drvTop | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output }
}

Write-Output "`n=== 9. C:\ ROOT CLUTTER, PROGRAMDATA, WINDOWS UPDATE & DELIVERY OPT ==="
$stdRoot = @('Windows','Program Files','Program Files (x86)','Users','ProgramData','PerfLogs','$Recycle.Bin','System Volume Information','Recovery','pagefile.sys','swapfile.sys','hiberfil.sys','DumpStack.log.tmp')
Get-ChildItem 'C:\' -Force | Where-Object { $_.Name -notin $stdRoot } | ForEach-Object {
    Write-Output ("C_RootItem: {0} | SizeMB={1} | LinkType={2}" -f $_.FullName, (Get-DirMB $_.FullName), (Get-PathLinkType $_.FullName))
}
if (Test-Path -LiteralPath 'C:\hiberfil.sys') {
    Write-Output ("C:\hiberfil.sys: {0:N2} MB" -f ((Get-Item -LiteralPath 'C:\hiberfil.sys' -Force).Length / 1MB))
}
$pdTop = Get-ChildItem 'C:\ProgramData' -Directory -Force | ForEach-Object {
    $mb = Get-DirMB $_.FullName
    if ($mb -ge 100) { [pscustomobject]@{ Folder=$_.Name; SizeMB=$mb } }
} | Sort-Object SizeMB -Descending
if ($pdTop) { ($pdTop | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Output }

$winTempMB = Get-DirMB 'C:\Windows\Temp'
$wuCacheMB = Get-DirMB 'C:\Windows\SoftwareDistribution\Download'
Write-Output ("Windows Temp (C:\Windows\Temp): {0} MB" -f $winTempMB)
Write-Output ("Windows Update Cache (SoftwareDistribution\Download): {0} MB" -f $wuCacheMB)
$doSvc = Get-Service DoSvc -ErrorAction SilentlyContinue
Write-Output ("Delivery Optimization Service (DoSvc): {0} ({1})" -f $doSvc.Status, $doSvc.StartType)
$doSnap = Get-DeliveryOptimizationPerfSnapThisMonth -ErrorAction SilentlyContinue
if ($doSnap) {
    Write-Output ("Delivery Optimization This Month: DownHttp={0:N2} MB | DownCacheHost={1:N2} MB | Upload={2:N2} MB" -f ($doSnap.DownloadHttpBytes/1MB), ($doSnap.DownloadCacheHostBytes/1MB), (($doSnap.UploadLanBytes + $doSnap.UploadInternetBytes)/1MB))
}

Write-Output "`n=== 9B. EXTRA WINDOWS & APP TARGETS ==="
$extraTargets = @(
    @{ Path = 'C:\$WinREAgent'; Note = 'Admin; clear only when RebootPending=False' },
    @{ Path = 'C:\Windows\Logs\CBS'; Note = 'Admin; CBS logs' },
    @{ Path = "$env:LOCALAPPDATA\Microsoft\PowerToys\Updates"; Note = 'Safe leftover setup binary' },
    @{ Path = "$env:LOCALAPPDATA\Google\GoogleUpdater\crx_cache"; Note = 'Inspect cached installer packages' },
    @{ Path = "$env:LOCALAPPDATA\Microsoft\Edge\User Data\Default\File System"; Note = 'EDGE UI ONLY (edge://settings/content/all)' },
    @{ Path = "$env:APPDATA\JetBrains"; Note = 'Inspect if JetBrains IDEs uninstalled' },
    @{ Path = "$env:APPDATA\open-whispr\audio"; Note = 'Inspect old voice recordings' }
)
foreach ($et in $extraTargets) {
    if (Test-Path -LiteralPath $et.Path) {
        $mb = Get-DirMB $et.Path
        if ($mb -ge 20) {
            Write-Output ("{0} | SizeMB={1} | {2}" -f $et.Path, $mb, $et.Note)
        }
    }
}

if (-not $isAdmin) {
    Write-Output "`n=== 10. AUTO-GENERATED ADMIN POWERSHELL BLOCK (SAFE ELEVATED TARGETS) ==="
    $adminCmds = New-Object System.Collections.Generic.List[string]
    if ($winTempMB -gt 0) { $adminCmds.Add("Remove-Item 'C:\Windows\Temp\*' -Recurse -Force -ErrorAction SilentlyContinue") }
    if ($wuCacheMB -gt 0) {
        $adminCmds.Add("Stop-Service wuauserv -Force -ErrorAction SilentlyContinue")
        $adminCmds.Add("Remove-Item 'C:\Windows\SoftwareDistribution\Download\*' -Recurse -Force -ErrorAction SilentlyContinue")
        $adminCmds.Add("Start-Service wuauserv -ErrorAction SilentlyContinue")
    }
    $adminCmds.Add("Delete-DeliveryOptimizationCache -Force -ErrorAction SilentlyContinue")
    foreach ($safeRoot in @('C:\$SysReset','C:\OneDriveTemp','C:\Windows.old','C:\AMD','C:\Temp')) {
        if (Test-Path -LiteralPath $safeRoot) {
            $adminCmds.Add("Remove-Item '$safeRoot' -Recurse -Force -ErrorAction SilentlyContinue")
        }
    }
    foreach ($vcGlob in @('C:\VC_RED.cab','C:\VC_RED.MSI','C:\vcredist.bmp','C:\globdata.ini','C:\install.exe','C:\install.ini','C:\eula.*.txt','C:\install.res.*.dll')) {
        if (Get-ChildItem $vcGlob -Force -ErrorAction SilentlyContinue) {
            $adminCmds.Add("Remove-Item '$vcGlob' -Force -ErrorAction SilentlyContinue")
        }
    }
    $adminCmds.Add("Dism.exe /Online /Cleanup-Image /StartComponentCleanup")
    if ($wizTreeExe) {
        $adminCmds.Add("# Optional fast MFT CSV export for -WizTreeCsv:")
        $adminCmds.Add("& '$wizTreeExe' 'C:\' /export=`"`$env:TEMP\wiztree-c.csv`" /admin=1 /exportfiles=0 /sortby=2")
    }
    Write-Output '```powershell'
    foreach ($line in $adminCmds) { Write-Output $line }
    Write-Output '```'
}
