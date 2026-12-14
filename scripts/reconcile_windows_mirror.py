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
from typing import Any, Dict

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


def reconcile_mirror_into_sqlite(repo_root: Path | str = ".") -> Dict[str, Any]:
    """DEF-005 idempotent mirror reconciler: upserts docs/archive/state/aasha_operational_mirror.json into SQLite."""
    root = Path(repo_root).resolve()
    mirror_path = root / "docs" / "archive" / "state" / "aasha_operational_mirror.json"
    if not mirror_path.is_file():
        mirror_path = root / "aasha_operational_mirror.json"
    db_path = root / "aasha_operational.db"
    if not mirror_path.is_file():
        return {"status": "MISSING_MIRROR", "reconciled_tables": {}}

    mirror = json.loads(mirror_path.read_text(encoding="utf-8"))
    tables = mirror.get("operational_db_tables", {})
    reconciled_counts: Dict[str, int] = {}

    conn = sqlite3.connect(str(db_path))
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS memory_nodes (id TEXT PRIMARY KEY, tier TEXT, key TEXT, value TEXT);
            CREATE TABLE IF NOT EXISTS lle_vocabulary (term_en TEXT NOT NULL, meaning_hi TEXT NOT NULL, dict_type TEXT NOT NULL, source_origin TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY (term_en, dict_type));
            CREATE TABLE IF NOT EXISTS reusable_mechanics (mechanic_id TEXT PRIMARY KEY, source_artifact TEXT NOT NULL, category TEXT NOT NULL, hook_name TEXT NOT NULL, qa_rule4_safe TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS open_source_foundations (foundation_id TEXT PRIMARY KEY, name TEXT NOT NULL, license TEXT NOT NULL, url TEXT NOT NULL, capability TEXT NOT NULL, verified_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS codebase_sources (asset_id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, license TEXT NOT NULL, origin_url TEXT NOT NULL, local_rel_path TEXT NOT NULL, sha256 TEXT NOT NULL, byte_size INTEGER NOT NULL, tags TEXT NOT NULL, drive_folder_id TEXT NOT NULL, cached_at TEXT NOT NULL);
            """
        )
        for tbl, rows in tables.items():
            if tbl == "sqlite_sequence" or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", tbl):
                continue
            if not rows:
                reconciled_counts[tbl] = 0
                continue
            existing_cols = {
                row[1] for row in conn.execute(f"PRAGMA table_info({tbl})").fetchall()
            }
            if not existing_cols:
                raw_cols = [c for c in rows[0].keys() if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", c)]
                col_defs = ", ".join(
                    f"{c} TEXT PRIMARY KEY" if idx == 0 else f"{c} TEXT"
                    for idx, c in enumerate(raw_cols)
                )
                conn.execute(f"CREATE TABLE IF NOT EXISTS {tbl} ({col_defs})")
                existing_cols = set(raw_cols)
            cols = [c for c in rows[0].keys() if c in existing_cols]
            if not cols:
                reconciled_counts[tbl] = 0
                continue
            placeholders = ",".join("?" for _ in cols)
            col_names = ",".join(cols)
            conn.executemany(
                f"INSERT OR IGNORE INTO {tbl} ({col_names}) VALUES ({placeholders})",
                [tuple(r.get(c) for c in cols) for r in rows],
            )
            reconciled_counts[tbl] = len(rows)
        conn.commit()
    finally:
        conn.close()

    return {
        "status": "RECONCILED_IDEMPOTENTLY",
        "mirror_lamport_epoch": mirror.get("lamport_epoch"),
        "reconciled_tables": reconciled_counts,
    }


if __name__ == "__main__":
    reconcile_workspace()
