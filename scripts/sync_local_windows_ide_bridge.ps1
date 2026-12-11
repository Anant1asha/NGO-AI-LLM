<#
.SYNOPSIS
  Plane 3 (Local Windows Workstation & IDE) <-> Plane 1 (Google Drive) <-> GitHub Bridge Script.
  Fetches verified .bundle files from the synced My Drive workspace (never syncing live .git/ or LOCK/cache.journal over Drive)
  and pushes to origin/aios/v2-bootstrap (and optionally master on NGO-AI-LLM).
#>
param(
  [ValidateSet("PullFromDrive", "PushToDriveAndGitHub", "FullBidirectionalSync")]
  [string]$Direction = "FullBidirectionalSync",
  [string]$WorkspaceRoot = (Split-Path -Parent $PSScriptRoot),
  [string]$DriveFolder = $(if ($env:AASHA_MY_DRIVE_ROOT) { $env:AASHA_MY_DRIVE_ROOT } else { Join-Path $env:USERPROFILE "My Drive\NGO AI LLM" }),
  [switch]$PushTrunk
)

$ErrorActionPreference = "Stop"
$TargetBranch = "aios/v2-bootstrap"
$ProdBranch = "master"

Set-Location $WorkspaceRoot
git checkout -B $TargetBranch

if ($Direction -in @("PullFromDrive", "FullBidirectionalSync")) {
  if ($DriveFolder -and (Test-Path $DriveFolder)) {
    $DeltaBundles = Get-ChildItem -Path $DriveFolder -Filter "aasha_aios_v2_bootstrap_delta_*.bundle" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime
    foreach ($db in $DeltaBundles) {
      Write-Host "==> [1/4] Verifying & fetching delta bundle $($db.FullName) ..."
      git bundle verify $db.FullName
      git fetch $db.FullName "refs/heads/${TargetBranch}:refs/remotes/bundle/aios-v2-bootstrap"
      git merge --no-edit bundle/aios-v2-bootstrap
    }

    if (-not $DeltaBundles) {
      $FullBundle = Join-Path $DriveFolder "aasha_aios_v2_bootstrap_full.bundle"
      if (Test-Path $FullBundle) {
        Write-Host "==> [1/4] Verifying & fetching full Drive bundle from $FullBundle ..."
        git bundle verify $FullBundle
        git fetch $FullBundle "refs/heads/${TargetBranch}:refs/remotes/bundle/aios-v2-bootstrap"
        git merge --no-edit bundle/aios-v2-bootstrap
      }
    }
  } else {
    Write-Warning "Drive folder not found ($DriveFolder); skipping bundle fetch."
  }

  Write-Host "==> [2/4] Reconciling docs/archive/state/aasha_operational_mirror.json into local SQLite (aasha_operational.db) ..."
  $env:PYTHONPATH = ".;src"
  $pyExe = Join-Path $WorkspaceRoot ".venv\Scripts\python.exe"
  if (-not (Test-Path $pyExe)) { $pyExe = "python" }
  & $pyExe scripts/reconcile_windows_mirror.py
}

if ($Direction -in @("PushToDriveAndGitHub", "FullBidirectionalSync")) {
  Write-Host "==> [3/4] Running pre-bundle gates & pushing to origin/$TargetBranch ..."
  node scripts/lint_staged_secrets.mjs
  node scripts/lint_superbrain_parity.mjs
  node scripts/lint_workflows.mjs
  git push origin $TargetBranch
  if ($PushTrunk) {
    Write-Host "==> [3b/4] Pushing $TargetBranch to $ProdBranch (NGO-AI-LLM trunk)..."
    git push origin "${TargetBranch}:${ProdBranch}"
  }

  Write-Host "==> [4/4] Rebuilding .bundle & dropping ONLY .bundle + report files to Google Drive (never .git/ or LOCK/cache.journal) ..."
  New-Item -ItemType Directory -Force -Path ".scratch" | Out-Null
  $BundleOut = Join-Path ".scratch" "aasha_aios_v2_bootstrap_full.bundle"
  git bundle create $BundleOut $TargetBranch
  git bundle verify $BundleOut
  if ($DriveFolder -and (Test-Path $DriveFolder)) {
    Copy-Item -Force $BundleOut, "docs/archive/state/AASHA_16_STAGE_LAST_EXECUTION_REPORT.json" "$DriveFolder\"
    Write-Host "✅ Synced verified bundle and execution report to $DriveFolder"
  }
}
