#!/usr/bin/env python3
"""Organize seed datasets (Downloads/archive & pavanshrivastav/safe-learning)
and maintain self-improving PDF -> PWA/HTML5 build telemetry in aasha_operational.db.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT_DIR / "aasha_operational.db"
DEFAULT_ARCHIVE = Path(r"c:\Users\admin\Downloads\archive")
MAX_BUNDLE_BYTES = 20_971_520  # 20 MiB single-file HTML5/PWA ceiling


def init_db(db_path: Path) -> sqlite3.Connection:
    """Initialize SQLite tables for seed datasets and chapter build telemetry."""
    con = sqlite3.connect(str(db_path))
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS seed_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_group TEXT NOT NULL,
            rel_path TEXT NOT NULL,
            sha256 TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            ext TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'INDEXED',
            updated_at TEXT NOT NULL,
            UNIQUE(source_group, rel_path)
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS chapter_build_telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chapter_id TEXT NOT NULL,
            source_pdf TEXT,
            output_html TEXT,
            bundle_bytes INTEGER NOT NULL DEFAULT 0,
            within_20mib INTEGER NOT NULL DEFAULT 1,
            reused_foundation_id TEXT,
            duration_ms INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL,
            notes TEXT,
            created_at TEXT NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS remediation_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            priority TEXT NOT NULL CHECK(priority IN ('P0', 'P1', 'P2', 'P3')),
            asset_id TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'PENDING',
            updated_at TEXT NOT NULL
        )
        """
    )
    con.commit()
    return con


DEFAULT_REMEDIATION_TASKS = [
    ("P0", "P311", "Remediate P311 simulation asset"),
    ("P0", "F22", "Remediate F22 simulation foundation"),
    ("P1", "P315", "Remediate P315 simulation asset"),
    ("P1", "F27", "Remediate F27 simulation foundation"),
    ("P1", "F28", "Remediate F28 simulation foundation"),
    ("P2", "P317-P320", "Remediate P317-P320 simulation batch"),
    ("P3", "TLN-TEAS", "Remediate TLN-TEAS integration"),
]


def seed_remediation_tasks(con: sqlite3.Connection) -> int:
    """Seed P0-P3 simulation remediation tasks if not already present."""
    now = datetime.now(timezone.utc).isoformat()
    for priority, asset_id, title in DEFAULT_REMEDIATION_TASKS:
        con.execute(
            """
            INSERT INTO remediation_tasks (priority, asset_id, title, status, updated_at)
            VALUES (?, ?, ?, 'PENDING', ?)
            ON CONFLICT(asset_id) DO NOTHING
            """,
            (priority, asset_id, title, now),
        )
    con.commit()
    row = con.execute("SELECT COUNT(*) FROM remediation_tasks").fetchone()
    return int(row[0]) if row else 0


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest for a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def index_archive(con: sqlite3.Connection, archive_dir: Path) -> int:
    """Index gurukul_2_v1 and ncert-tutor files into seed_assets."""
    if not archive_dir.exists():
        return 0
    now = datetime.now(timezone.utc).isoformat()
    count = 0
    for group_dir in sorted(p for p in archive_dir.iterdir() if p.is_dir()):
        group_name = group_dir.name
        for file_path in group_dir.rglob("*"):
            if not file_path.is_file():
                continue
            rel = str(file_path.relative_to(group_dir)).replace("\\", "/")
            digest = sha256_file(file_path)
            size = file_path.stat().st_size
            con.execute(
                """
                INSERT INTO seed_assets (source_group, rel_path, sha256, size_bytes, ext, status, updated_at)
                VALUES (?, ?, ?, ?, ?, 'INDEXED', ?)
                ON CONFLICT(source_group, rel_path) DO UPDATE SET
                    sha256=excluded.sha256,
                    size_bytes=excluded.size_bytes,
                    updated_at=excluded.updated_at
                """,
                (group_name, rel, digest, size, file_path.suffix.lower(), now),
            )
            count += 1
    con.commit()
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description="Organize AASHA seed dataset & SQLite DB")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--dry-run", action="store_true", help="Skip indexing large archive trees")
    args = parser.parse_args()

    con = init_db(args.db)
    remediation_count = seed_remediation_tasks(con)
    indexed = 0 if args.dry_run else index_archive(con, args.archive)
    summary = {
        "db_path": str(args.db),
        "archive_dir": str(args.archive),
        "dry_run": args.dry_run,
        "indexed_files": indexed,
        "remediation_tasks_total": remediation_count,
        "kaggle_dataset": "pavanshrivastav/safe-learning",
        "max_bundle_bytes": MAX_BUNDLE_BYTES,
    }
    print(json.dumps(summary, indent=2))
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
