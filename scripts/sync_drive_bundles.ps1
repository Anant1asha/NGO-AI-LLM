# C:\Users\admin\Downloads\NGO AI LLM\scripts\sync_drive_bundles.ps1
[CmdletBinding()]
param(
    [string]$RepoRoot = "",
    [string]$Branch = "aios/v2-bootstrap",
    [string]$DriveSync = "",
    [switch]$ForceFullBundle
)

$ErrorActionPreference = "Stop"
if (-not $RepoRoot) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
}
Set-Location $RepoRoot

# 1. Resolve active Google Drive sync directories (check NGO AI LLM first, plus AASHA_AIOS_SYNC & Other computers)
$DriveCandidates = @()
if ($DriveSync) { $DriveCandidates += $DriveSync }
$DriveCandidates += @(
    "G:\My Drive\NGO AI LLM",
    "G:\My Drive\AASHA_AIOS_SYNC",
    "G:\My Drive\Other computers\My Laptop\NGO AI LLM",
    "H:\Other computers\My Laptop\NGO AI LLM"
)
$ActiveDriveDirs = @($DriveCandidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -Unique)
$DriveDir = $ActiveDriveDirs | Select-Object -First 1

if (-not $DriveDir) {
    Write-Warning "No mounted Google Drive sync folder found. Proceeding with Git remote sync only."
} else {
    Write-Host "[SYNC] Active Google Drive Plane: $DriveDir" -ForegroundColor Cyan
}

# Clean Google Drive desktop.ini artifacts inside .git before git operations
Get-ChildItem -Path ".git","Aasha-AI\.git" -Filter "desktop.ini" -Recurse -Force -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

# Ensure we are on the locked task branch (block main, master, HEAD, production, release)
$CurrentBranch = (git rev-parse --abbrev-ref HEAD).Trim()
$ProtectedBranches = @("main", "master", "HEAD", "production", "release", "")
if ($CurrentBranch -in $ProtectedBranches -or $CurrentBranch -ne $Branch) {
    throw "SAFETY ABORT: Refusing automated sync while checked out on '$CurrentBranch'. Strictly locked to '$Branch'."
}

# 2. INBOUND FIRST: Apply all chronological delta bundles built by Online Colab/Drive Loop
$ScratchDir = Join-Path $RepoRoot ".scratch"
New-Item -ItemType Directory -Path $ScratchDir -Force | Out-Null
$LocalStateFile = Join-Path $ScratchDir "pc_drive_sync_state.json"

$AppliedBundles = @()
if (Test-Path $LocalStateFile) {
    try {
        $StateObj = Get-Content $LocalStateFile -Raw | ConvertFrom-Json
        if ($StateObj.appliedDriveBundles) {
            $AppliedBundles = @($StateObj.appliedDriveBundles)
        }
    } catch {
        Write-Warning "Could not parse existing .scratch/pc_drive_sync_state.json; will verify bundle commits via git."
    }
}

foreach ($ScanDir in $ActiveDriveDirs) {
    $DeltaBundles = Get-ChildItem -Path $ScanDir -Filter "aasha_aios_v2_bootstrap_delta_*.bundle" -ErrorAction SilentlyContinue |
        Sort-Object Name

    foreach ($Bundle in $DeltaBundles) {
        if ($AppliedBundles -contains $Bundle.Name) {
            continue
        }
        Write-Host "[INBOUND] Verifying & applying online bundle from $($ScanDir): $($Bundle.Name)" -ForegroundColor Yellow
        $null = git bundle verify $Bundle.FullName 2>&1
        if ($LASTEXITCODE -eq 0) {
            git fetch $Bundle.FullName "${Branch}:refs/remotes/drive/${Branch}"
            git merge --no-edit "refs/remotes/drive/${Branch}"
            $AppliedBundles += $Bundle.Name
            Write-Host "[INBOUND] Merged $($Bundle.Name) successfully." -ForegroundColor Green
        } else {
            Write-Warning "[INBOUND] Base commit missing for $($Bundle.Name); checking full fallback bundle."
            $FullDriveBundle = Join-Path $ScanDir "aasha_aios_v2_bootstrap_full.bundle"
            if (Test-Path $FullDriveBundle) {
                $null = git bundle verify $FullDriveBundle 2>&1
                if ($LASTEXITCODE -eq 0) {
                    git fetch $FullDriveBundle "${Branch}:refs/remotes/drive/${Branch}"
                    git merge --no-edit "refs/remotes/drive/${Branch}"
                    $AppliedBundles += $Bundle.Name
                }
            }
        }
    }

    # Sync COLAB_ANTIGRAVITY_STATE.json into .scratch if present on Drive
    $ColabStateDrive = Join-Path $ScanDir "COLAB_ANTIGRAVITY_STATE.json"
    if (Test-Path $ColabStateDrive) {
        Copy-Item -Path $ColabStateDrive -Destination (Join-Path $ScratchDir "COLAB_ANTIGRAVITY_STATE.json") -Force
        Write-Host "[INBOUND] Synced COLAB_ANTIGRAVITY_STATE.json from $ScanDir -> .scratch/" -ForegroundColor Cyan
    }

    # Pull any verified HTML5 modules (< 20 MiB, 0 external URLs) from Drive HITL_REVIEW_QUEUE
    $DriveHitl = Join-Path $ScanDir "HITL_REVIEW_QUEUE"
    if (Test-Path $DriveHitl) {
        $LocalHitl = Join-Path $RepoRoot "HITL_REVIEW_QUEUE"
        New-Item -ItemType Directory -Path $LocalHitl -Force | Out-Null
        $HtmlFiles = Get-ChildItem -Path $DriveHitl -Filter "*.html" -ErrorAction SilentlyContinue
        foreach ($Hf in $HtmlFiles) {
            if ($Hf.Length -le 20971520) {
                $Content = Get-Content -Path $Hf.FullName -Raw -ErrorAction SilentlyContinue
                if ($Content -and ($Content -notmatch 'https?://(?!www\.w3\.org/1999/xhtml)')) {
                    Copy-Item -Path $Hf.FullName -Destination (Join-Path $LocalHitl $Hf.Name) -Force
                    Write-Host "[INBOUND] Staged verified module from Drive HITL_REVIEW_QUEUE: $($Hf.Name)" -ForegroundColor Green
                } else {
                    Write-Warning "[INBOUND] Skipped $($Hf.Name): failed external URL invariant."
                }
            } else {
                Write-Warning "[INBOUND] Skipped $($Hf.Name): exceeds 20 MiB ceiling."
            }
        }
    }
}

# 3. REMOTE RECONCILE: Fetch & merge origin/aios/v2-bootstrap before pushing
Write-Host "[GIT] Fetching and merging origin/$Branch..." -ForegroundColor Cyan
git fetch origin $Branch
if ($LASTEXITCODE -eq 0) {
    git merge --no-edit "origin/$Branch"
    if ($LASTEXITCODE -ne 0) { throw "git merge origin/$Branch failed" }
}

Write-Host "[GIT] Pushing verified $Branch to origin..." -ForegroundColor Cyan
git push origin "${Branch}:${Branch}"
if ($LASTEXITCODE -ne 0) { throw "git push origin $Branch failed" }

# 4. OUTBOUND DRIVE BUNDLE (Staged in %TEMP% to avoid Google Drive FUSE hang)
$LocalHead = (git rev-parse HEAD).Trim()
if ($DriveDir) {
    $LastSyncedFile = Join-Path $DriveDir ".last_pc_synced_sha"
    $LastSyncedSha = if (Test-Path $LastSyncedFile) { (Get-Content $LastSyncedFile -Raw).Trim() } else { "" }

    if (-not $ForceFullBundle -and $LocalHead -eq $LastSyncedSha) {
        Write-Host "[OUTBOUND] Local HEAD ($LocalHead) already synced to Drive. Skipping redundant bundle creation." -ForegroundColor Green
    } else {
        $TempDir = Join-Path $env:TEMP "aasha_bundle_stage"
        New-Item -ItemType Directory -Path $TempDir -Force | Out-Null

        $Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
        $HasBase = $false
        $CommitCount = 0
        if ($LastSyncedSha) {
            git cat-file -e "$LastSyncedSha^{commit}" 2>$null
            if ($LASTEXITCODE -eq 0) {
                $HasBase = $true
                $CommitCount = [int](git rev-list --count "$LastSyncedSha..HEAD" 2>$null)
            }
        }

        if (-not $ForceFullBundle -and $HasBase -and $CommitCount -gt 0) {
            $BundleName = "aasha_aios_v2_bootstrap_pc_delta_$Stamp.bundle"
            $TempBundle = Join-Path $TempDir $BundleName
            Write-Host "[OUTBOUND] Creating fast delta bundle ($LastSyncedSha..HEAD, $CommitCount commits) in TEMP..." -ForegroundColor Cyan
            git bundle create $TempBundle "$LastSyncedSha..HEAD" $Branch
            if ($LASTEXITCODE -ne 0) { throw "git bundle create delta failed" }
        } else {
            $BundleName = "aasha_aios_v2_bootstrap_pc_full.bundle"
            $TempBundle = Join-Path $TempDir $BundleName
            Write-Host "[OUTBOUND] Creating full bundle in TEMP (avoiding Drive FUSE lock)..." -ForegroundColor Cyan
            git bundle create $TempBundle $Branch
            if ($LASTEXITCODE -ne 0) { throw "git bundle create full failed" }
        }

        $DestBundle = Join-Path $DriveDir $BundleName
        Move-Item -Path $TempBundle -Destination $DestBundle -Force
        Set-Content -Path $LastSyncedFile -Value $LocalHead -NoNewline
        Write-Host "[OUTBOUND] Synced $BundleName ($([math]::Round((Get-Item $DestBundle).Length / 1KB, 1)) KB) to $DriveDir" -ForegroundColor Green
    }

    $PcStatePayload = @{
        version             = "6.0.0"
        release_status      = "PENDING_REVIEW"
        head                = $LocalHead
        branch              = $Branch
        synced_utc          = (Get-Date).ToUniversalTime().ToString("o")
        drive_dir           = $DriveDir
        appliedDriveBundles = $AppliedBundles
    } | ConvertTo-Json -Depth 4

    Set-Content -Path $LocalStateFile -Value $PcStatePayload -Encoding UTF8
    Set-Content -Path (Join-Path $DriveDir "PC_ANTIGRAVITY_STATE.json") -Value $PcStatePayload -Encoding UTF8
}

Write-Host "[DONE] Bidirectional Drive + Git sync completed cleanly. HEAD=$LocalHead" -ForegroundColor Green
