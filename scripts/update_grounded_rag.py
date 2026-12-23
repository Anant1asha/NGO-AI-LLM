#!/usr/bin/env python3
"""AASHA AIOS v6 — Loop-Updated Grounded RAG Indexer (SQLite FTS5).

Rebuilds/upserts a deterministic, offline-safe SQLite FTS5 RAG database
(`.local/aasha_grounded_rag.db`) from verified local databases, manifests,
and optional Kaggle CSV datasets (e.g., gurukul_dataset.csv,
math_simulation_dataset.csv) so every engineering loop refreshes grounded
context and prevents hallucination.

Never stores raw secrets. Never writes .db files to Google Drive.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAG_DB = REPO_ROOT / ".local" / "aasha_grounded_rag.db"
DEFAULT_RECEIPT = REPO_ROOT / "manifests" / "AASHA_RAG_RECEIPT.json"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def _init_db(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rag_chunks (
            chunk_id TEXT PRIMARY KEY,
            source_type TEXT NOT NULL,
            source_ref TEXT NOT NULL,
            board TEXT DEFAULT '',
            grade TEXT DEFAULT '',
            subject TEXT DEFAULT '',
            title TEXT DEFAULT '',
            content TEXT NOT NULL,
            content_sha256 TEXT NOT NULL,
            updated_at_utc TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS rag_chunks_fts USING fts5(
            chunk_id UNINDEXED,
            source_type,
            board,
            grade,
            subject,
            title,
            content,
            content='rag_chunks',
            content_rowid='rowid'
        )
        """
    )
    conn.commit()


def _upsert(conn: sqlite3.Connection, rows: List[Tuple], now: str) -> int:
    inserted = 0
    for chunk_id, source_type, source_ref, board, grade, subject, title, content in rows:
        content = (content or "").strip()
        if not content:
            continue
        digest = _sha256(f"{source_type}|{source_ref}|{title}|{content}")
        conn.execute(
            """
            INSERT INTO rag_chunks (
                chunk_id, source_type, source_ref, board, grade, subject, title,
                content, content_sha256, updated_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(chunk_id) DO UPDATE SET
                board=excluded.board,
                grade=excluded.grade,
                subject=excluded.subject,
                title=excluded.title,
                content=excluded.content,
                content_sha256=excluded.content_sha256,
                updated_at_utc=excluded.updated_at_utc
            """,
            (chunk_id, source_type, source_ref, str(board or ""), str(grade or ""),
             str(subject or ""), str(title or ""), content[:4000], digest, now),
        )
        inserted += 1
    return inserted


def _index_local_db(repo_root: Path) -> Tuple[List[Tuple], Dict[str, int]]:
    rows: List[Tuple] = []
    counts: Dict[str, int] = {}

    local_db = repo_root / "Aasha-AI" / "server" / "aasha_local.db"
    if local_db.exists():
        c = sqlite3.connect(str(local_db))
        try:
            seen_chapters = set()
            for r in c.execute(
                "SELECT chapter_id, title, subject, grade, board, tln_json "
                "FROM studio_compiled_chapters ORDER BY id DESC"
            ):
                cid, title, subj, grade, board, meta_json = r
                if cid in seen_chapters:
                    continue
                seen_chapters.add(cid)
                body = f"Chapter {cid}: {title}. Board={board}, Grade={grade}, Subject={subj}."
                rows.append((f"ch:{cid}", "compiled_chapter", "aasha_local.db#studio_compiled_chapters",
                             board, grade, subj, f"{cid} {title}", body))
            counts["compiled_chapters_unique"] = len(seen_chapters)
        except Exception as e:
            counts["aasha_local_error"] = 1
        finally:
            c.close()

    op_db = repo_root / "aasha_operational.db"
    if op_db.exists():
        c = sqlite3.connect(str(op_db))
        try:
            lle_cnt = 0
            for term, hi_meaning, cat, src in c.execute(
                "SELECT term_en, meaning_hi, dict_type, source_origin FROM lle_vocabulary"
            ):
                rows.append((
                    f"lle:{term}:{cat}", "lle_vocabulary", f"aasha_operational.db#lle_vocabulary:{src}",
                    "NCERT", "", cat or "vocab", str(term), f"{term} -> {hi_meaning} ({cat}, source={src})"
                ))
                lle_cnt += 1
            counts["lle_vocabulary"] = lle_cnt

            wm_cnt = 0
            for word, meaning, tier, src in c.execute(
                "SELECT word, hindi_meaning, domain, source_chapter_id FROM wm_compounding_lexicon"
            ):
                if "अभी उपलब्ध नहीं है" in str(meaning):
                    continue
                rows.append((
                    f"wm:{word}", "wm_lexicon", f"aasha_operational.db#wm_compounding_lexicon:{src}",
                    "NCERT", "", tier or "core", str(word), f"{word}: {meaning} (tier={tier})"
                ))
                wm_cnt += 1
            counts["wm_compounding_lexicon_resolved"] = wm_cnt
        except Exception:
            counts["aasha_operational_error"] = 1
        finally:
            c.close()

    oss_db = repo_root / ".local" / "aasha_oss_catalog.db"
    if oss_db.exists():
        c = sqlite3.connect(str(oss_db))
        try:
            oss_cnt = 0
            for r in c.execute(
                "SELECT full_name, category, license_spdx, stars, description FROM oss_libraries"
            ):
                full_name, cat, lic, stars, desc = r
                rows.append((
                    f"oss:{full_name}", "oss_library", ".local/aasha_oss_catalog.db#oss_libraries",
                    "OSS", "", cat or "", str(full_name),
                    f"{full_name} ({lic}, {stars} stars, {cat}): {desc}"
                ))
                oss_cnt += 1
            counts["oss_libraries"] = oss_cnt
        except Exception:
            pass
        finally:
            c.close()

    return rows, counts


def _index_manifests(repo_root: Path) -> Tuple[List[Tuple], Dict[str, int]]:
    rows: List[Tuple] = []
    counts: Dict[str, int] = {}

    k12_idx = repo_root / "HITL_REVIEW_QUEUE" / "K12_CURRICULUM_INDEX.json"
    if k12_idx.exists():
        try:
            data = json.loads(k12_idx.read_text(encoding="utf-8"))
            items = data if isinstance(data, list) else data.get("modules") or data.get("chapters") or []
            n = 0
            for item in items:
                if not isinstance(item, dict):
                    continue
                cid = str(item.get("chapter_id") or item.get("id") or f"k12_{n}")
                title = str(item.get("title") or cid)
                rows.append((
                    f"k12:{cid}", "k12_curriculum_index", "HITL_REVIEW_QUEUE/K12_CURRICULUM_INDEX.json",
                    str(item.get("board", "NCERT")), str(item.get("grade", "")),
                    str(item.get("subject", "")), title, json.dumps(item, ensure_ascii=False)[:2000]
                ))
                n += 1
            counts["k12_curriculum_index"] = n
        except Exception:
            pass

    for mf in sorted((repo_root / "manifests").glob("*.json")):
        if mf.name == "AASHA_RAG_RECEIPT.json":
            continue
        try:
            txt = mf.read_text(encoding="utf-8", errors="ignore")
            rows.append((
                f"manifest:{mf.name}", "manifest", f"manifests/{mf.name}",
                "AASHA", "", "governance", mf.stem, txt[:3000]
            ))
            counts["manifests"] = counts.get("manifests", 0) + 1
        except Exception:
            pass

    return rows, counts


def _index_extra_csv(csv_paths: List[Path], max_rows_per_csv: int = 500) -> Tuple[List[Tuple], Dict[str, int]]:
    rows: List[Tuple] = []
    counts: Dict[str, int] = {}
    for cp in csv_paths:
        if not cp.exists():
            continue
        n = 0
        try:
            with cp.open("r", encoding="utf-8", errors="ignore", newline="") as f:
                reader = csv.DictReader(f)
                for i, rec in enumerate(reader):
                    if i >= max_rows_per_csv:
                        break
                    text = " | ".join(f"{k}={str(v)[:240]}" for k, v in rec.items() if v)
                    board = rec.get("board") or rec.get("Board") or "NCERT"
                    grade = rec.get("grade") or rec.get("class") or rec.get("Class") or ""
                    subj = rec.get("subject") or rec.get("Subject") or rec.get("topic") or ""
                    title = str(rec.get("title") or rec.get("chapter") or rec.get("question") or f"{cp.stem}#{i}")[:120]
                    rows.append((f"csv:{cp.name}:{i}", "dataset_csv", str(cp.name),
                                 str(board), str(grade), str(subj), title, text))
                    n += 1
        except Exception:
            pass
        counts[f"csv:{cp.name}"] = n
    return rows, counts


def _rebuild_fts(conn: sqlite3.Connection) -> None:
    conn.execute("INSERT INTO rag_chunks_fts(rag_chunks_fts) VALUES('rebuild')")
    conn.commit()


def main() -> int:
    ap = argparse.ArgumentParser(description="Update AASHA grounded SQLite FTS5 RAG index")
    ap.add_argument("--rag-db", default=str(DEFAULT_RAG_DB))
    ap.add_argument("--receipt", default=str(DEFAULT_RECEIPT))
    ap.add_argument("--extra-csv", action="append", default=[])
    ap.add_argument("--max-csv-rows", type=int, default=500)
    ap.add_argument("--query", default="", help="Optional smoke-test FTS5 query")
    args = ap.parse_args()

    rag_db = Path(args.rag_db)
    rag_db.parent.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()

    conn = sqlite3.connect(str(rag_db))
    _init_db(conn)

    all_rows: List[Tuple] = []
    source_counts: Dict[str, int] = {}

    db_rows, db_cnt = _index_local_db(REPO_ROOT)
    all_rows.extend(db_rows)
    source_counts.update(db_cnt)

    mf_rows, mf_cnt = _index_manifests(REPO_ROOT)
    all_rows.extend(mf_rows)
    source_counts.update(mf_cnt)

    csv_rows, csv_cnt = _index_extra_csv([Path(p) for p in args.extra_csv], args.max_csv_rows)
    all_rows.extend(csv_rows)
    source_counts.update(csv_cnt)

    upserted = _upsert(conn, all_rows, now)
    _rebuild_fts(conn)
    total_chunks = conn.execute("SELECT COUNT(*) FROM rag_chunks").fetchone()[0]

    smoke_hits = []
    if args.query:
        for r in conn.execute(
            "SELECT chunk_id, source_type, title, snippet(rag_chunks_fts, 6, '[', ']', '...', 14) "
            "FROM rag_chunks_fts WHERE rag_chunks_fts MATCH ? LIMIT 5",
            (args.query,),
        ):
            smoke_hits.append({"chunk_id": r[0], "source_type": r[1], "title": r[2], "snippet": r[3]})

    conn.close()

    receipt = {
        "schema_version": "aasha.rag_receipt.v1",
        "updated_at_utc": now,
        "rag_db_local_path": str(rag_db.relative_to(REPO_ROOT)) if rag_db.is_relative_to(REPO_ROOT) else str(rag_db),
        "rag_db_bytes": rag_db.stat().st_size,
        "upserted_this_run": upserted,
        "total_chunks": total_chunks,
        "source_counts": source_counts,
        "smoke_query": args.query or None,
        "smoke_hits": smoke_hits,
    }
    receipt_path = Path(args.receipt)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
