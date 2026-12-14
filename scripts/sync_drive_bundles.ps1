<#
.SYNOPSIS
  Auto-detecting Google Drive bundle sync for AASHA AIOS (aios/v2-bootstrap).
  Pulls Colab/Kaggle delta or full zip bundles first, fast-forward merges,
  pushes strictly to origin/aios/v2-bootstrap, and exports PC full bundle + state.
#>
param(
  [string]$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
  [string]$DriveSync = ""
)

$ErrorActionPreference = "Stop"
$TargetBranch = "aios/v2-bootstrap"

function Resolve-DriveSyncPath {
  param([string]$Explicit, [string]$RepoPath)
  if ($Explicit -and (Test-Path $Explicit)) {
    return (Resolve-Path $Explicit).Path
  }
  $candidates = @(
    "G:\My Drive\Other computers\My Laptop\NGO AI LLM",
    "G:\My Drive\NGO AI LLM",
    "G:\My Drive\AASHA_AIOS_SYNC",
    $RepoPath
  )
  foreach ($c in $candidates) {
    if ($c -and (Test-Path $c)) {
      return (Resolve-Path $c).Path
    }
  }
  throw "No valid DriveSync directory found."
}

$ResolvedDriveSync = Resolve-DriveSyncPath -Explicit $DriveSync -RepoPath $Repo
Write-Host "[drive:sync] Repo      : $Repo"
Write-Host "[drive:sync] DriveSync : $ResolvedDriveSync"

Push-Location $Repo
try {
  # Purge Google Drive desktop.ini artifacts inside .git before git operations
  Get-ChildItem -Path ".git" -Filter "desktop.ini" -Recurse -Force -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

  git checkout $TargetBranch
  if ($LASTEXITCODE -ne 0) { throw "Failed to checkout $TargetBranch" }

  $currentBranch = (git rev-parse --abbrev-ref HEAD).Trim()
  if ($currentBranch -ne $TargetBranch -or $currentBranch -eq "main" -or $currentBranch -eq "master") {
    throw "[BRANCH-GUARD] Prohibited branch '$currentBranch'. Strictly locked to '$TargetBranch'."
  }

  # 1. Pull-first: ingest Colab/Kaggle delta bundles or full zip bundle
  $deltas = Get-ChildItem -Path $ResolvedDriveSync -Filter "aasha_aios_v2_bootstrap_delta_*.bundle" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime
  if ($deltas -and $deltas.Count -gt 0) {
    foreach ($d in $deltas) {
      Write-Host "[drive:sync] Verifying delta bundle: $($d.Name)"
      git bundle verify $d.FullName
      if ($LASTEXITCODE -ne 0) { throw "Bundle verification failed: $($d.FullName)" }
      git fetch $d.FullName "refs/heads/${TargetBranch}:refs/remotes/drive/${TargetBranch}"
      if ($LASTEXITCODE -ne 0) { throw "Failed to fetch from $($d.FullName)" }
      git merge --ff-only "refs/remotes/drive/${TargetBranch}"
      if ($LASTEXITCODE -ne 0) { throw "Fast-forward merge failed for $($d.Name)" }
    }
  } else {
    $zip = Join-Path $ResolvedDriveSync "aasha_aios_v2_bootstrap_bundle.zip"
    if (Test-Path $zip) {
      Write-Host "[drive:sync] Extracting full bundle zip: $zip"
      $extractDir = Join-Path $env:TEMP "aasha_sync"
      Expand-Archive -Path $zip -DestinationPath $extractDir -Force
      $fullBundle = Join-Path $extractDir "aasha_aios_v2_bootstrap_full.bundle"
      if (Test-Path $fullBundle) {
        git bundle verify $fullBundle
        if ($LASTEXITCODE -ne 0) { throw "Bundle verification failed: $fullBundle" }
        git fetch $fullBundle "refs/heads/${TargetBranch}:refs/remotes/drive/${TargetBranch}"
        if ($LASTEXITCODE -ne 0) { throw "Failed to fetch from $fullBundle" }
        git merge --ff-only "refs/remotes/drive/${TargetBranch}"
        if ($LASTEXITCODE -ne 0) { throw "Fast-forward merge failed for $fullBundle" }
      }
    } else {
      Write-Host "[drive:sync] No new delta or zip bundles found in $ResolvedDriveSync."
    }
  }

  # 2. Fetch & merge origin/aios/v2-bootstrap if remote advanced, then push strictly to origin/aios/v2-bootstrap
  Write-Host "[drive:sync] Fetching origin/$TargetBranch..."
  git fetch origin $TargetBranch
  if ($LASTEXITCODE -eq 0) {
    $aheadBehind = (git rev-list --left-right --count "HEAD...FETCH_HEAD").Trim()
    Write-Host "[drive:sync] Local vs origin/$TargetBranch (ahead behind): $aheadBehind"
    git merge FETCH_HEAD --no-edit
    if ($LASTEXITCODE -ne 0) { throw "git merge FETCH_HEAD failed" }
  }
  Write-Host "[drive:sync] Pushing $TargetBranch to origin..."
  git push origin "${TargetBranch}:${TargetBranch}"
  if ($LASTEXITCODE -ne 0) { throw "git push origin ${TargetBranch} failed" }

  # 3. Export PC full bundle (build on local NTFS temp, then copy to DriveSync) and state
  $tempBundle = Join-Path $env:TEMP "aasha_aios_v2_bootstrap_pc_full.bundle"
  $pcBundle = Join-Path $ResolvedDriveSync "aasha_aios_v2_bootstrap_pc_full.bundle"
  Write-Host "[drive:sync] Creating PC bundle: $pcBundle"
  git bundle create $tempBundle --all
  if ($LASTEXITCODE -ne 0) { throw "git bundle create failed" }
  Copy-Item -Path $tempBundle -Destination $pcBundle -Force
  Remove-Item -Path $tempBundle -Force -ErrorAction SilentlyContinue

  $statePath = Join-Path $ResolvedDriveSync "PC_ANTIGRAVITY_STATE.json"
  @{
    head       = (git rev-parse HEAD).Trim()
    branch     = $TargetBranch
    synced_utc = (Get-Date).ToUniversalTime().ToString("o")
  } | ConvertTo-Json | Set-Content -Path $statePath -Encoding UTF8

  Write-Host "[drive:sync] Completed successfully. HEAD=$((git rev-parse HEAD).Trim())"
} finally {
  Pop-Location
}
