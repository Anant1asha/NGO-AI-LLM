#!/usr/bin/env python3
"""
AASHA AIOS — Windows Mirror & Approved Offline Module Reconciler

Verifies offline HTML5 modules staged in APPROVED_RELEASES/ (<= 20 MiB, 0 external URLs),
removes Windows desktop.ini artifacts, promotes verified modules to dist/verified_offline_modules/,
records cryptographic receipts in aasha_operational.db, and updates PC_ANTIGRAVITY_STATE.json atomically.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MAX_BUNDLE_BYTES = 20_971_520  # 20 MiB strict ceiling
_RAW_URL_RE = re.compile(r"https?://[^\s'\"<>\\)]+", re.IGNORECASE)
_ALLOWED_XMLNS_URLS = frozenset(
    {
        "http://www.w3.org/2000/svg",
        "http://www.w3.org/1999/xlink",
        "http://www.w3.org/1998/Math/MathML",
        "http://www.w3.org/1999/xhtml",
    }
)


def get_workspace_paths(workspace_root: Path | None = None) -> dict[str, Path]:
    root = workspace_root or Path(os.environ.get("AASHA_WORKSPACE_ROOT", r"C:\Users\admin\Downloads\NGO AI LLM"))
    return {
        "workspace_root": root,
        "approved_dir": root / "APPROVED_RELEASES",
        "dist_release_dir": root / "dist" / "verified_offline_modules",
        "state_path": root / "PC_ANTIGRAVITY_STATE.json",
        "db_path": root / "aasha_operational.db",
    }


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def verify_offline_bundle(html_path: Path) -> tuple[bool, str]:
    size = html_path.stat().st_size
    if size > MAX_BUNDLE_BYTES:
        return False, f"BUNDLE_SIZE_EXCEEDED ({size} > {MAX_BUNDLE_BYTES})"
    content = html_path.read_text(encoding="utf-8", errors="ignore")
    for match in _RAW_URL_RE.findall(content):
        if match.rstrip("/") not in _ALLOWED_XMLNS_URLS:
            return False, f"UNSUPERVISED_EXTERNAL_URL_DETECTED ({match})"
    return True, "PASS"


def remove_windows_desktop_ini(root: Path) -> int:
    removed = 0
    for ini in root.rglob("desktop.ini"):
        try:
            ini.unlink()
            removed += 1
        except OSError:
            pass
    return removed


def reconcile_sqlite_ledger(promoted_records: list[dict], db_path: Path) -> None:
    if not promoted_records:
        return
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS offline_module_releases (
            bundle_name TEXT PRIMARY KEY,
            sha256 TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            source_worker TEXT NOT NULL,
            promoted_utc TEXT NOT NULL
        )
        """
    )
    for rec in promoted_records:
        conn.execute(
            """
            INSERT INTO offline_module_releases (bundle_name, sha256, size_bytes, source_worker, promoted_utc)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(bundle_name) DO UPDATE SET
                sha256=excluded.sha256,
                size_bytes=excluded.size_bytes,
                source_worker=excluded.source_worker,
                promoted_utc=excluded.promoted_utc
            """,
            (rec["bundle_name"], rec["sha256"], rec["size_bytes"], rec["source_worker"], rec["promoted_utc"]),
        )
    conn.commit()
    conn.close()


def reconcile_workspace(workspace_root: Path | None = None) -> dict:
    paths = get_workspace_paths(workspace_root)
    paths["approved_dir"].mkdir(parents=True, exist_ok=True)
    paths["dist_release_dir"].mkdir(parents=True, exist_ok=True)

    cleaned_ini = remove_windows_desktop_ini(paths["workspace_root"])
    if cleaned_ini:
        print(f"[CLEAN] Removed {cleaned_ini} desktop.ini file(s)")

    promoted: list[dict] = []
    blocked: list[dict] = []
    for html_file in sorted(paths["approved_dir"].glob("*.html")):
        ok, reason = verify_offline_bundle(html_file)
        if not ok:
            print(f"[BLOCKED] {html_file.name}: {reason}")
            blocked.append({"bundle_name": html_file.name, "reason": reason})
            continue
        dest = paths["dist_release_dir"] / html_file.name
        digest = sha256_file(html_file)
        if not dest.exists() or sha256_file(dest) != digest:
            shutil.copy2(html_file, dest)
            promoted.append(
                {
                    "bundle_name": html_file.name,
                    "sha256": digest,
                    "size_bytes": dest.stat().st_size,
                    "source_worker": "kaggle-t4x2-drive-mirror",
                    "promoted_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
            print(f"[PROMOTED] {html_file.name} ({dest.stat().st_size:,} bytes | sha256={digest[:12]})")

    reconcile_sqlite_ledger(promoted, paths["db_path"])
    state = json.loads(paths["state_path"].read_text(encoding="utf-8")) if paths["state_path"].exists() else {}
    if "lastCloudGpuBatch" in state and isinstance(state["lastCloudGpuBatch"], dict):
        state["lastCloudGpuBatch"]["git_sync_pending_local_pc"] = False
    state["lastWindowsMirrorReconcile"] = {
        "promoted_count": len(promoted),
        "blocked_count": len(blocked),
        "promoted_files": [p["bundle_name"] for p in promoted],
        "blocked_files": blocked,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }
    atomic_write_json(paths["state_path"], state)
    print(f"[OK] Reconciled {len(promoted)} approved bundle(s) into {paths['dist_release_dir']}")
    return state["lastWindowsMirrorReconcile"]


def reconcile_mirror_into_sqlite(workspace_root: Path | None = None) -> dict:
    """Idempotently verify/reconcile approved mirror state and SQLite tables without duplicating rows."""
    paths = get_workspace_paths(workspace_root)
    mirror_res = reconcile_workspace(paths["workspace_root"])
    db_path = paths["db_path"]
    reconciled_tables: list[str] = []
    lle_count = 0
    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS offline_module_releases (
                    bundle_name TEXT PRIMARY KEY,
                    sha256 TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    source_worker TEXT NOT NULL,
                    promoted_utc TEXT NOT NULL
                )
                """
            )
            reconciled_tables = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).fetchall()
            ]
            if "lle_vocabulary" in reconciled_tables:
                lle_count = conn.execute("SELECT COUNT(*) FROM lle_vocabulary").fetchone()[0]
            conn.commit()
        finally:
            conn.close()
    return {
        "status": "RECONCILED_IDEMPOTENTLY",
        "db_path": str(db_path),
        "reconciled_tables": reconciled_tables,
        "lle_vocabulary_count": lle_count,
        "promoted_count": mirror_res.get("promoted_count", 0),
        "blocked_count": mirror_res.get("blocked_count", 0),
    }


if __name__ == "__main__":
    reconcile_workspace()
