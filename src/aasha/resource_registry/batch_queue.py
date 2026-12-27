"""Deterministic Syllabus Batch Queue Planner (Pre-Extracted First -> Delta OCR).

Reads normalized rows from data/k12_resource_registry.sqlite3 and produces a
resumable, priority-ordered JSONL batch queue covering the full K-12 syllabus
while skipping already-compiled canary chapters and preserving provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_DB = Path("data/k12_resource_registry.sqlite3")
DEFAULT_QUEUE = Path("output/syllabus_batch_queue_v1.jsonl")
DEFAULT_SUMMARY = Path("output/syllabus_batch_queue_summary_v1.json")

CANARY_ALREADY_COMPILED = {"bejm109.pdf", "ceev101.pdf", "cemm101.pdf", "eemm101.pdf", "fegp101.pdf"}
CORE_SUBJECTS = {"Mathematics", "Science", "EVS", "Social Science", "English", "Hindi"}


def _wave_for(row: sqlite3.Row) -> tuple[int, str, bool]:
    src = row["source_id"]
    board = row["board"] or ""
    subj = row["subject"] or ""
    if src == "github.project-anuvaad.anuvaad-ocr-corpus":
        if board == "NCERT":
            return (1, "WAVE_1_ANUVAAD_NCERT_ZERO_OCR", False)
        return (5, "WAVE_5_ANUVAAD_STATE_ZERO_OCR", False)
    if board == "NCERT" and subj in CORE_SUBJECTS:
        return (2, "WAVE_2_NCERT_CORE_PDFS", True)
    if board == "UPMSP":
        return (3, "WAVE_3_UPMSP_STATE_PDFS", True)
    if board == "NIOS":
        return (4, "WAVE_4_NIOS_OPEN_SCHOOL_PDFS", True)
    if board == "NCERT":
        return (4, "WAVE_4_NCERT_ELECTIVE_PDFS", True)
    return (6, "WAVE_6_OTHER_STATES_PDFS", True)


def build_batch_queue(
    db_path: Path = DEFAULT_DB,
    queue_path: Path = DEFAULT_QUEUE,
    summary_path: Path = DEFAULT_SUMMARY,
) -> dict[str, Any]:
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT asset_id, source_id, external_id, board, grade, subject, medium, title, source_url
            FROM resource_assets
            WHERE board != ''
            """
        ).fetchall()

    items = []
    skipped_canary = 0
    wave_counts: Counter[str] = Counter()
    board_counts: Counter[str] = Counter()

    for r in rows:
        fname = (r["title"] or r["external_id"] or "").split("/")[-1].lower()
        if fname in CANARY_ALREADY_COMPILED:
            skipped_canary += 1
            continue
        prio, wave, ocr_needed = _wave_for(r)
        batch_key = f"{r['source_id']}|{r['external_id']}"
        item = {
            "job_id": hashlib.sha256(batch_key.encode("utf-8")).hexdigest()[:16],
            "priority": prio,
            "wave": wave,
            "source_id": r["source_id"],
            "board": r["board"],
            "grade": r["grade"],
            "subject": r["subject"],
            "medium": r["medium"],
            "title": r["title"],
            "source_url": r["source_url"],
            "ocr_policy": "delta_only" if ocr_needed else "none_pre_extracted",
            "license_tier": "TIER_3_PRIVATE_REFERENCE_ONLY",
            "release_status": "PENDING_REVIEW",
        }
        items.append(item)
        wave_counts[wave] += 1
        board_counts[r["board"]] += 1

    items.sort(
        key=lambda x: (
            x["priority"],
            int(x["grade"]) if str(x["grade"]).isdigit() else 99,
            x["board"],
            x["subject"],
            x["medium"],
            x["title"],
        )
    )

    with queue_path.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")

    summary = {
        "schema_version": "aasha.syllabus_batch_queue.v1",
        "total_queued_items": len(items),
        "skipped_canary_already_compiled": skipped_canary,
        "pre_extracted_zero_ocr_count": sum(1 for x in items if x["ocr_policy"] == "none_pre_extracted"),
        "delta_ocr_pdf_count": sum(1 for x in items if x["ocr_policy"] == "delta_only"),
        "waves": dict(sorted(wave_counts.items())),
        "top_boards": dict(board_counts.most_common(12)),
        "queue_file": str(queue_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Build full-syllabus prioritized batch queue")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    args = parser.parse_args()
    print(json.dumps(build_batch_queue(args.db, args.queue, args.summary), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
