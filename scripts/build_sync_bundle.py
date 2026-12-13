"""
Canonical AASHA AIOS Sync Bundle Builder
Generates and verifies:
  1. aasha_aios_v2_bootstrap_full.bundle (full git history + aios/v2-bootstrap)
  2. aasha_aios_v2_bootstrap_bundle.zip (git-tracked repo snapshot + embedded aasha_aios_v2_bootstrap_full.bundle at root)
"""
from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path


def build_and_verify_bundles(repo_root: Path, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "gc", "--prune=now"], cwd=repo_root, check=True)

    bundle_dir = repo_root / ".scratch"
    bundle_dir.mkdir(parents=True, exist_ok=True)
    bundle_in_workspace = bundle_dir / "aasha_aios_v2_bootstrap_full.bundle"
    subprocess.run(
        ["git", "bundle", "create", str(bundle_in_workspace), "--all"],
        cwd=repo_root,
        check=True,
    )
    subprocess.run(
        ["git", "bundle", "verify", str(bundle_in_workspace)],
        cwd=repo_root,
        check=True,
    )

    bundle_out = output_dir / "aasha_aios_v2_bootstrap_full.bundle"
    shutil.copy2(bundle_in_workspace, bundle_out)

    # Track 3 optimization: package ONLY git-tracked files (excludes dist/, node_modules/, build/, *.bundle, *.db)
    # so the sync zip stays compact (< 60 MB vs 200+ MB) and never triggers scheduled-run timeouts.
    tracked_raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=repo_root)
    tracked_paths = [p.decode("utf-8", errors="surrogateescape") for p in tracked_raw.split(b"\x00") if p]

    zip_out = output_dir / "aasha_aios_v2_bootstrap_bundle.zip"
    with zipfile.ZipFile(zip_out, "w", zipfile.ZIP_DEFLATED) as zf:
        for rel in tracked_paths:
            if rel.endswith(".pyc"):
                continue
            fp = repo_root / rel
            if fp.is_file():
                zf.write(fp, rel)
        # Always embed the verified .bundle at the root of the zip so plain zip extracts can still git-fetch
        zf.write(bundle_in_workspace, "aasha_aios_v2_bootstrap_full.bundle")

    head_sha = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=repo_root, text=True
    ).strip()

    with zipfile.ZipFile(zip_out, "r") as zf:
        names = set(zf.namelist())
        assert "aasha_aios_v2_bootstrap_full.bundle" in names, "Missing .bundle inside zip!"
        assert "src/aasha/orchestrator/perseus_widget_engine.py" in names, "Missing perseus_widget_engine.py in zip!"
        assert "src/aasha/orchestrator/gurukul_dataset_ingestor.py" in names, "Missing gurukul_dataset_ingestor.py in zip!"

    return {
        "head_sha": head_sha,
        "bundle_path": str(bundle_out),
        "bundle_bytes": bundle_out.stat().st_size,
        "zip_path": str(zip_out),
        "zip_bytes": zip_out.stat().st_size,
    }


if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    out = repo / ".scratch" / "bundles"
    res = build_and_verify_bundles(repo, out)
    print(res)
