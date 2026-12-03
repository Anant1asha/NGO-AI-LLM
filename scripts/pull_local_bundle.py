"""Zero-intervention local git bundle/zip puller for Windows & Google Drive repos.

Handles:
1. Extracting `aasha_aios_v2_bootstrap_full.bundle` from `.zip` archives if needed.
2. Purging Google Drive `desktop.ini` artifacts inside `.git/` before git operations.
3. Running `git bundle verify` and fetching `aios/v2-bootstrap` into `refs/remotes/bundle/aios-v2-bootstrap`.
4. Fast-forwarding if the target repo is clean on `aios/v2-bootstrap`, or safely
   updating an isolated worktree if the target repo has uncommitted changes.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path


def purge_git_desktop_ini(repo_root: Path) -> int:
    """Remove Google Drive `desktop.ini` files inside `.git/` that break git ref parsing."""
    git_dir = repo_root / ".git"
    if not git_dir.is_dir():
        return 0
    removed = 0
    for ini in git_dir.rglob("desktop.ini"):
        try:
            ini.unlink()
            removed += 1
        except OSError:
            pass
    return removed


def resolve_bundle_path(source: Path, tmp_dir: Path) -> Path:
    """Return path to a `.bundle` file, extracting it from a `.zip` if necessary."""
    if source.suffix.lower() != ".zip":
        return source
    with zipfile.ZipFile(source, "r") as zf:
        candidates = [n for n in zf.namelist() if n.endswith("aasha_aios_v2_bootstrap_full.bundle")]
        if not candidates:
            candidates = [n for n in zf.namelist() if n.endswith(".bundle")]
        if not candidates:
            raise FileNotFoundError(f"No .bundle file found inside {source}")
        target_name = candidates[0]
        extracted = Path(zf.extract(target_name, tmp_dir))
        return extracted


def run_git(repo_root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        text=True,
        capture_output=True,
        check=check,
    )


def pull_bundle(repo_root: Path, source: Path, branch: str = "aios/v2-bootstrap", worktree_dir: Path | None = None) -> dict:
    removed = purge_git_desktop_ini(repo_root)
    with tempfile.TemporaryDirectory() as td:
        bundle_path = resolve_bundle_path(source, Path(td))
        verify_res = run_git(repo_root, "bundle", "verify", str(bundle_path))
        ref_spec = f"refs/heads/{branch}:refs/remotes/bundle/{branch.replace('/', '-')}"
        run_git(repo_root, "fetch", str(bundle_path), ref_spec)
        fetched_sha = run_git(
            repo_root, "rev-parse", f"refs/remotes/bundle/{branch.replace('/', '-')}"
        ).stdout.strip()

    status_out = run_git(repo_root, "status", "--porcelain").stdout.strip()
    current_branch = run_git(repo_root, "branch", "--show-current").stdout.strip()

    mode = "fetched_only"
    if not status_out and current_branch == branch:
        run_git(repo_root, "merge", "--ff-only", fetched_sha)
        mode = "fast_forwarded"
    elif worktree_dir is not None:
        if worktree_dir.exists():
            wt_status = run_git(worktree_dir, "status", "--porcelain", check=False).stdout.strip()
            if not wt_status:
                run_git(worktree_dir, "checkout", "--detach", fetched_sha)
                mode = "worktree_updated"
        else:
            run_git(repo_root, "worktree", "add", "--detach", str(worktree_dir), fetched_sha)
            mode = "worktree_created"

    return {
        "ok": True,
        "desktop_ini_removed": removed,
        "fetched_sha": fetched_sha,
        "mode": mode,
        "verify_summary": verify_res.stdout.strip().splitlines()[0] if verify_res.stdout else "ok",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Zero-intervention local bundle/zip puller")
    parser.add_argument("source", type=Path, help="Path to .bundle or .zip containing aasha_aios_v2_bootstrap_full.bundle")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Target git repository root")
    parser.add_argument("--branch", default="aios/v2-bootstrap", help="Branch name inside bundle")
    parser.add_argument("--worktree", type=Path, default=None, help="Isolated worktree path if target repo is dirty")
    args = parser.parse_args()
    result = pull_bundle(args.repo.resolve(), args.source.resolve(), args.branch, args.worktree.resolve() if args.worktree else None)
    print(result)


if __name__ == "__main__":
    main()
