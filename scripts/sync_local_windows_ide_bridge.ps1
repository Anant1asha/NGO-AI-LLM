<#
.SYNOPSIS
  Plane 3 (Local Windows Workstation & IDE) <-> Plane 1 (Google Drive) <-> GitHub Bridge Script.
  Fetches verified .bundle files from H:\Other computers\My Laptop\NGO AI LLM\ (never syncing live .git/ over Drive)
  and pushes to origin/aios/v2-bootstrap (and optionally main/master).
#>
param(
  [ValidateSet("PullFromDrive", "PushToDriveAndGitHub", "FullBidirectionalSync")]
  [string]$Direction = "FullBidirectionalSync",
  [string]$WorkspaceRoot = "$PWD",
  [string]$DriveFolder = "",
  [switch]$PushTrunk
)

$ErrorActionPreference = "Stop"
$TargetBranch = "aios/v2-bootstrap"

if (-not $DriveFolder) {
  $Candidates = @(
    "H:\Other computers\My Laptop\NGO AI LLM",
    "G:\Other computers\My Laptop\NGO AI LLM",
    "G:\My Drive\NGO AI LLM",
    "$env:USERPROFILE\Google Drive\NGO AI LLM",
    "$env:USERPROFILE\My Drive\NGO AI LLM"
  )
  foreach ($c in $Candidates) {
    if (Test-Path $c) { $DriveFolder = $c; break }
  }
}

Set-Location $WorkspaceRoot
git checkout -B $TargetBranch

if ($Direction -in @("PullFromDrive", "FullBidirectionalSync")) {
  if ($DriveFolder -and (Test-Path $DriveFolder)) {
    $FullBundle = Join-Path $DriveFolder "aasha_aios_v2_bootstrap_full.bundle"
    if (Test-Path $FullBundle) {
      Write-Host "==> [1/4] Verifying & fetching full Drive bundle from $FullBundle ..."
      git bundle verify $FullBundle
      git fetch $FullBundle "${TargetBranch}:refs/remotes/drive/${TargetBranch}"
      git merge --ff-only "refs/remotes/drive/${TargetBranch}"
    }

    $DeltaBundles = Get-ChildItem -Path $DriveFolder -Filter "aasha_aios_v2_bootstrap_delta_*.bundle" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime
    foreach ($db in $DeltaBundles) {
      Write-Host "==> [1b/4] Verifying & fetching delta bundle $($db.FullName) ..."
      git bundle verify $db.FullName
      git fetch $db.FullName "${TargetBranch}:refs/remotes/drive/${TargetBranch}"
      git merge --ff-only "refs/remotes/drive/${TargetBranch}"
    }
  } else {
    Write-Warning "Drive folder not found ($DriveFolder); skipping bundle fetch."
  }

  Write-Host "==> [2/4] Reconciling aasha_operational_mirror.json into local SQLite (aasha_operational.db) ..."
  $env:PYTHONPATH = ".;src"
  python scripts/reconcile_windows_mirror.py
}

if ($Direction -in @("PushToDriveAndGitHub", "FullBidirectionalSync")) {
  Write-Host "==> [3/4] Running SEC-001 secret scanner & pushing strictly to origin/$TargetBranch ..."
  node scripts/lint_staged_secrets.mjs
  git push origin $TargetBranch
  if ($PushTrunk) {
    Write-Host "==> [3b/4] Pushing $TargetBranch to main/master..."
    git push origin "${TargetBranch}:main"
  }

  Write-Host "==> [4/4] Rebuilding .bundle & dropping ONLY .bundle + report files to Google Drive (never .git/) ..."
  git bundle create aasha_aios_v2_bootstrap_full.bundle $TargetBranch
  git bundle verify aasha_aios_v2_bootstrap_full.bundle
  if ($DriveFolder -and (Test-Path $DriveFolder)) {
    Copy-Item -Force aasha_aios_v2_bootstrap_full.bundle, AASHA_16_STAGE_LAST_EXECUTION_REPORT.json "$DriveFolder\"
    Write-Host "✅ Synced verified bundle and execution report to $DriveFolder"
  }
}
