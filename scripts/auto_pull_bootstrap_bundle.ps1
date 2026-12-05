<#
.SYNOPSIS
    Autonomous PC-Startup Git Bundle & Zip Puller for AASHA (aios/v2-bootstrap)
.DESCRIPTION
    Runs at PC logon/startup. Searches Downloads and Google Drive for the newest
    aasha_aios_v2_bootstrap_delta_*.bundle, aasha_aios_v2_bootstrap_full.bundle, or
    aasha_aios_v2_bootstrap_bundle*.zip, backs up any blocking untracked Aasha-AI/
    files (preserving .env and node_modules), fetches aios/v2-bootstrap, and checks it out.
#>

param(
    [string]$RepoPath = "C:\Users\Ritik\My Drive\NGO AI LLM",
    [string]$TargetBranch = "aios/v2-bootstrap",
    [string]$LogPath = "C:\Users\Ritik\Downloads\aasha_auto_pull.log"
)

$ErrorActionPreference = "Continue"
$ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")

function Write-Log([string]$msg) {
    Add-Content -Path $LogPath -Value "[$ts] $msg" -ErrorAction SilentlyContinue
}

if (-not (Test-Path (Join-Path $RepoPath ".git"))) {
    Write-Log "ERROR: Repo not found at $RepoPath"
    exit 1
}

Set-Location $RepoPath

# 1. Purge Google Drive desktop.ini artifacts inside .git
Get-ChildItem -Path ".git" -Filter "desktop.ini" -Recurse -Force -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

# 2. Locate newest bundle or zip across Downloads and Drive
$searchRoots = @("C:\Users\Ritik\Downloads", "C:\Users\Ritik\My Drive", "G:\My Drive") | Where-Object { Test-Path $_ }
$candidates = @()
foreach ($root in $searchRoots) {
    $candidates += Get-ChildItem -Path $root -Filter "aasha_aios_v2_bootstrap_delta_*.bundle" -Depth 1 -ErrorAction SilentlyContinue
    $candidates += Get-ChildItem -Path $root -Filter "aasha_aios_v2_bootstrap_full.bundle" -Depth 1 -ErrorAction SilentlyContinue
    $candidates += Get-ChildItem -Path $root -Filter "aasha_aios_v2_bootstrap_bundle*.zip" -Depth 1 -ErrorAction SilentlyContinue
}

$newest = $candidates | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $newest) {
    Write-Log "INFO: No bootstrap bundle or zip found."
    exit 0
}

$bundleFile = $null
if ($newest.Extension -eq ".zip") {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [System.IO.Compression.ZipFile]::OpenRead($newest.FullName)
    $entry = $zip.Entries | Where-Object { $_.Name -like "*.bundle" } | Select-Object -First 1
    if ($entry) {
        $bundleFile = "C:\Users\Ritik\Downloads\$($entry.Name)"
        if ((-not (Test-Path $bundleFile)) -or ((Get-Item $bundleFile).LastWriteTime -lt $newest.LastWriteTime)) {
            [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $bundleFile, $true)
            Write-Log "INFO: Extracted $($entry.Name) from $($newest.Name)"
        }
    }
    $zip.Dispose()
} else {
    $bundleFile = $newest.FullName
}

if (-not $bundleFile -or -not (Test-Path $bundleFile)) {
    Write-Log "INFO: Newest archive ($($newest.Name)) had no .bundle file; skipping."
    exit 0
}

# 3. Verify bundle and check target commit
$headsOut = git bundle list-heads $bundleFile 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Log "WARN: Bundle list-heads failed for $bundleFile"
    exit 1
}

$bundleSha = ($headsOut | Where-Object { $_ -match "refs/heads/$TargetBranch$" } | ForEach-Object { ($_ -split "\s+")[0] }) | Select-Object -First 1
if (-not $bundleSha) {
    Write-Log "WARN: Branch $TargetBranch not found in $bundleFile"
    exit 0
}

$currentHead = (git rev-parse HEAD 2>$null).Trim()
$currentBranch = (git rev-parse --abbrev-ref HEAD 2>$null).Trim()

if (($currentBranch -eq $TargetBranch) -and ($currentHead -eq $bundleSha)) {
    Write-Log "OK: Already on $TargetBranch at $($bundleSha.Substring(0,7))"
    exit 0
}

# 4. Backup untracked Aasha-AI/ if switching from master and it blocks checkout
if (($currentBranch -ne $TargetBranch) -and (Test-Path "Aasha-AI")) {
    $isTracked = git ls-files Aasha-AI
    if (-not $isTracked) {
        $bakDir = "C:\Users\Ritik\Downloads\aasha_untracked_backup_$((Get-Date).ToString('yyyyMMdd_HHmmss'))"
        Move-Item -Path "Aasha-AI" -Destination $bakDir -Force
        Write-Log "INFO: Backed up untracked Aasha-AI to $bakDir"
    }
}

# 5. Fetch into remote tracking ref (safe even when target branch is checked out) and fast-forward/checkout
$remoteRef = "refs/remotes/bundle/aios-v2-bootstrap"
git fetch $bundleFile "+refs/heads/$TargetBranch`:$remoteRef" 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Log "ERROR: git fetch failed from $bundleFile"
    exit 1
}

if ($currentBranch -ne $TargetBranch) {
    git checkout -B $TargetBranch $remoteRef 2>$null | Out-Null
} else {
    git merge --ff-only $remoteRef 2>$null | Out-Null
}
if ($LASTEXITCODE -ne 0) {
    Write-Log "ERROR: git checkout/merge $TargetBranch failed"
    exit 1
}

$newHead = (git rev-parse --short HEAD 2>$null).Trim()
Write-Log "SUCCESS: Checked out $TargetBranch at $newHead from $bundleFile"
exit 0
