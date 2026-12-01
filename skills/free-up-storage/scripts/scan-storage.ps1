<#
.SYNOPSIS
  Read-only Windows storage audit helper for the free-up-storage skill.
.DESCRIPTION
  Inspects drive free space, elevation status, *-updater folders, dev caches,
  AppData\Local\Temp (>24h vs <24h), .gemini breakdown, duplicate Uninstall entries,
  and large Downloads/Desktop files without modifying anything on disk.
#>
$ErrorActionPreference = 'SilentlyContinue'

function Get-DirMB([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return 0 }
    $item = Get-Item -LiteralPath $Path -Force
    if (-not $item.PSIsContainer) { return [math]::Round(($item.Length / 1MB), 2) }
    $sum = (Get-ChildItem -LiteralPath $Path -Recurse -Force -File | Measure-Object Length -Sum).Sum
    if ($null -eq $sum) { return 0 }
    return [math]::Round(($sum / 1MB), 2)
}

Write-Host '=== 1. DRIVES & ELEVATION ==='
Get-PSDrive -PSProvider FileSystem | Select-Object Name,
    @{N='UsedGB';E={[math]::Round($_.Used/1GB, 2)}},
    @{N='FreeGB';E={[math]::Round($_.Free/1GB, 2)}} | Format-Table -AutoSize
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Output "IsAdmin=$isAdmin"

Write-Host "`n=== 2. *-UPDATER INSTALLER CACHES (AppData\Local) ==="
Get-ChildItem "$env:LOCALAPPDATA" -Directory -Force | Where-Object { $_.Name -like '*updater*' } | ForEach-Object {
    [pscustomobject]@{ Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LastWrite=$_.LastWriteTime }
} | Sort-Object SizeMB -Descending | Format-Table -AutoSize

Write-Host '=== 3. PACKAGE & DEV CACHES ==='
$devTargets = @(
    "$env:LOCALAPPDATA\npm-cache",
    "$env:LOCALAPPDATA\pip\cache",
    "$env:LOCALAPPDATA\uv",
    "$env:APPDATA\uv",
    "$env:LOCALAPPDATA\go-build",
    "$env:USERPROFILE\.nuget\packages",
    "$env:USERPROFILE\.gradle",
    "$env:LOCALAPPDATA\Package Cache"
)
foreach ($d in $devTargets) {
    if (Test-Path -LiteralPath $d) {
        $lt = (Get-Item -LiteralPath $d -Force).LinkType
        Write-Output ("{0} | SizeMB={1} | LinkType={2}" -f $d, (Get-DirMB $d), $(if($lt){$lt}else{'None'}))
    }
}

Write-Host "`n=== 4. TEMP BREAKDOWN (>24h vs <24h) ==="
$cutoff = (Get-Date).AddHours(-24)
$recentMB = 0; $oldMB = 0
Get-ChildItem "$env:LOCALAPPDATA\Temp" -Force | ForEach-Object {
    $mb = Get-DirMB $_.FullName
    if ($_.LastWriteTime -gt $cutoff) { $recentMB += $mb } else { $oldMB += $mb }
}
Write-Output ("Temp Recent (<24h): {0:N2} MB | Eligible (>24h): {1:N2} MB" -f $recentMB, $oldMB)

Write-Host "`n=== 5. TOP APPDATA\LOCAL (>100 MB) & ROAMING (>100 MB) ==="
Get-ChildItem "$env:LOCALAPPDATA" -Directory -Force | Where-Object { -not $_.LinkType } | ForEach-Object {
    [pscustomobject]@{ Scope='Local'; Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LastWrite=$_.LastWriteTime }
} | Where-Object { $_.SizeMB -ge 100 } | Sort-Object SizeMB -Descending | Select-Object -First 25 | Format-Table -AutoSize

Get-ChildItem "$env:APPDATA" -Directory -Force | Where-Object { -not $_.LinkType } | ForEach-Object {
    [pscustomobject]@{ Scope='Roaming'; Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LastWrite=$_.LastWriteTime }
} | Where-Object { $_.SizeMB -ge 100 } | Sort-Object SizeMB -Descending | Select-Object -First 15 | Format-Table -AutoSize

Write-Host '=== 6. .GEMINI BREAKDOWN ==='
if (Test-Path "$env:USERPROFILE\.gemini") {
    Get-ChildItem "$env:USERPROFILE\.gemini" -Force | ForEach-Object {
        [pscustomobject]@{ Folder=$_.Name; SizeMB=(Get-DirMB $_.FullName); LastWrite=$_.LastWriteTime }
    } | Sort-Object SizeMB -Descending | Format-Table -AutoSize
}

Write-Host '=== 7. DUPLICATE INSTALLED APP NAMES ==='
$regPaths = @(
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
)
Get-ItemProperty $regPaths | Where-Object { $_.DisplayName } | Group-Object DisplayName | Where-Object { $_.Count -gt 1 } | ForEach-Object {
    $vers = ($_.Group | ForEach-Object { "$($_.DisplayVersion) [$($_.PSParentPath -replace '.*\\','')]" }) -join '; '
    Write-Output "$($_.Name) ($($_.Count)x) -> $vers"
}

Write-Host "`n=== 8. LARGE FILES IN DOWNLOADS / DESKTOP (>25 MB) ==="
foreach ($u in @("$env:USERPROFILE\Downloads", "$env:USERPROFILE\Desktop")) {
    Get-ChildItem $u -Recurse -File -Force | Where-Object { $_.Length -ge 25MB } | ForEach-Object {
        [pscustomobject]@{ SizeMB=[math]::Round($_.Length/1MB, 1); LastWrite=$_.LastWriteTime; File=$_.FullName }
    } | Sort-Object SizeMB -Descending | Format-Table -AutoSize
}

Write-Host "`n=== 9. C:\ ROOT CLUTTER, WINDOWS UPDATE & DELIVERY OPTIMIZATION ==="
$rootClutter = @('C:\VC_RED.cab','C:\VC_RED.MSI','C:\AMD','C:\Temp','C:\OneDriveTemp','C:\$SysReset','C:\Windows.old')
foreach ($rc in $rootClutter) {
    if (Test-Path -LiteralPath $rc) {
        Write-Output ("RootItem: {0} | SizeMB={1}" -f $rc, (Get-DirMB $rc))
    }
}
Write-Output ("Windows Temp (C:\Windows\Temp): {0} MB" -f (Get-DirMB 'C:\Windows\Temp'))
Write-Output ("Windows Update Cache (SoftwareDistribution\Download): {0} MB" -f (Get-DirMB 'C:\Windows\SoftwareDistribution\Download'))
$doSvc = Get-Service DoSvc -ErrorAction SilentlyContinue
Write-Output ("Delivery Optimization Service (DoSvc): {0} ({1})" -f $doSvc.Status, $doSvc.StartType)
$doSnap = Get-DeliveryOptimizationPerfSnapThisMonth -ErrorAction SilentlyContinue
if ($doSnap) {
    Write-Output ("Delivery Optimization This Month: DownHttp={0:N2} MB | DownCacheHost={1:N2} MB | Upload={2:N2} MB" -f ($doSnap.DownloadHttpBytes/1MB), ($doSnap.DownloadCacheHostBytes/1MB), (($doSnap.UploadLanBytes + $doSnap.UploadInternetBytes)/1MB))
}
