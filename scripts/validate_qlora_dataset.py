#!/usr/bin/env python3
"""AASHA AIOS v6 — Deterministic Validator for 4-Task QLoRA Training JSONL.

Validates NCERT/CBSE-grounded JSONL datasets for Phase B QLoRA training:
  1. tln_extraction
  2. non_leaking_hint
  3. lle_bilingual_adaptation
  4. widget_routing

Zero external dependencies. Enforces:
  - Schema & provenance completeness (board/grade/subject/source_pdf/source_page)
  - No eval-only contamination (eval_only must be false)
  - No duplicate example_id values
  - Zero external URLs / CDNs (allows http://www.w3.org/ XML namespaces)
  - Anti-spoiler guard for non_leaking_hint
  - Devanagari Hindi + preserved numeric token check for lle_bilingual_adaptation
  - Source exercise count invariant (SOURCE_EXERCISE_COUNT <= CONTRACT_EXERCISE_COUNT)
  - Verified offline widget allowlist & license gate (blocks PhET / BLOCKED_* targets)
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

SCHEMA_VERSION = "aasha.qlora.4task.v1"
VALID_TASKS = {
    "tln_extraction",
    "non_leaking_hint",
    "lle_bilingual_adaptation",
    "widget_routing",
}
VALID_BOARDS = {"NCERT", "CBSE", "STATE_BOARD"}
VALID_REVIEW_STATUS = {"PENDING_REVIEW", "TEACHER_APPROVED", "SUPER_ADMIN_CERTIFIED"}
VALID_SOURCE_TYPES = {"textbook_canonical", "teacher_authored_verified"}
VALID_SPLITS = {"train", "val", "holdout"}

EXAMPLE_ID_RE = re.compile(r"^[A-Z0-9_-]{6,64}$")
EXTERNAL_URL_RE = re.compile(r"(?:https?:)?//[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:/[^\s\"']*)?", re.IGNORECASE)
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
DEFAULT_AVR_ALLOWLIST = {f"AVR-P{i}" for i in range(301, 322)}
BLOCKED_TARGET_PATTERNS = ("phet", "phetsims", "nalanda", "scicqa", "sci-cqa", "blocked_")


def _find_external_urls(obj: Any) -> List[str]:
    text = json.dumps(obj, ensure_ascii=False)
    hits: List[str] = []
    for m in EXTERNAL_URL_RE.finditer(text):
        u = m.group(0)
        if "www.w3.org/" in u.lower():
            continue
        hits.append(u)
    return hits


def _contains_answer_leak(hint_text: str, expected_answer: Any, forbidden_tokens: List[str]) -> Optional[str]:
    low_hint = hint_text.lower()
    candidates: List[str] = []
    ans = str(expected_answer).strip()
    if ans:
        candidates.append(ans)
    for tok in forbidden_tokens:
        t = str(tok).strip()
        if t:
            candidates.append(t)

    for cand in candidates:
        c_low = cand.lower()
        if re.fullmatch(r"-?\d+(?:\.\d+)?", c_low):
            if re.search(rf"(?<![\w])(?<!\d\.){re.escape(c_low)}(?!\d)(?!\.\d)", low_hint):
                return cand
        elif len(c_low) >= 3 and c_low in low_hint:
            return cand
    return None


def _load_db_widget_gates(db_path: Optional[Path]) -> Tuple[Set[str], Set[str]]:
    allowed = set(DEFAULT_AVR_ALLOWLIST)
    blocked: Set[str] = set()
    if not db_path or not db_path.exists():
        return allowed, blocked
    conn = sqlite3.connect(str(db_path))
    try:
        for asset_id, asset_type, decision in conn.execute(
            "SELECT asset_id, asset_type, decision FROM unified_assets"
        ):
            aid = str(asset_id or "")
            dec = str(decision or "")
            if aid.startswith("avr:"):
                allowed.add(aid.split(":", 1)[1].upper())
            elif aid.startswith("target:"):
                tid = aid.split(":", 1)[1].upper()
                if dec.startswith("BLOCKED") or asset_type == "eval_dataset":
                    blocked.add(tid)
                else:
                    allowed.add(tid)
    except sqlite3.Error:
        pass
    finally:
        conn.close()
    return allowed, blocked


def validate_record(
    rec: Dict[str, Any],
    line_no: int,
    seen_ids: Set[str],
    allowed_widgets: Set[str],
    blocked_targets: Set[str],
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    def err(code: str, msg: str) -> None:
        errors.append(f"L{line_no} [{code}] {msg}")

    if not isinstance(rec, dict):
        err("NOT_OBJECT", "Record must be a JSON object.")
        return errors, warnings

    for req_key in ("example_id", "schema_version", "task", "provenance", "review_status", "eval_only", "instruction", "input", "target"):
        if req_key not in rec:
            err("MISSING_FIELD", f"Missing required field '{req_key}'.")

    eid = str(rec.get("example_id") or "")
    if eid:
        if not EXAMPLE_ID_RE.match(eid):
            err("INVALID_EXAMPLE_ID", f"'{eid}' must match ^[A-Z0-9_-]{{6,64}}$.")
        elif eid in seen_ids:
            err("DUPLICATE_EXAMPLE_ID", f"Duplicate example_id '{eid}'.")
        seen_ids.add(eid)

    if rec.get("schema_version") != SCHEMA_VERSION:
        err("SCHEMA_VERSION_MISMATCH", f"Expected '{SCHEMA_VERSION}', got '{rec.get('schema_version')}'.")

    task = str(rec.get("task") or "")
    if task not in VALID_TASKS:
        err("INVALID_TASK", f"Task '{task}' not in {sorted(VALID_TASKS)}.")

    split = rec.get("split", "train")
    if split not in VALID_SPLITS:
        err("INVALID_SPLIT", f"Split '{split}' not in {sorted(VALID_SPLITS)}.")

    if rec.get("review_status") not in VALID_REVIEW_STATUS:
        err("INVALID_REVIEW_STATUS", f"Invalid review_status '{rec.get('review_status')}'.")

    if rec.get("eval_only") is not False:
        err("EVAL_ONLY_CONTAMINATION", "eval_only must be explicitly false for training JSONL.")

    prov = rec.get("provenance")
    if isinstance(prov, dict):
        if prov.get("board") not in VALID_BOARDS:
            err("INVALID_BOARD", f"Board '{prov.get('board')}' not in {sorted(VALID_BOARDS)}.")
        grade = prov.get("grade")
        if not isinstance(grade, int) or isinstance(grade, bool) or not (1 <= grade <= 12):
            err("INVALID_GRADE", f"Grade must be int 1..12, got {grade!r}.")
        if not str(prov.get("subject") or "").strip():
            err("MISSING_SUBJECT", "provenance.subject must be non-empty.")
        if not str(prov.get("source_pdf") or "").strip():
            err("MISSING_SOURCE_PDF", "provenance.source_pdf must be non-empty.")
        spage = prov.get("source_page")
        if not isinstance(spage, int) or isinstance(spage, bool) or spage < 1:
            err("INVALID_SOURCE_PAGE", f"provenance.source_page must be int >= 1, got {spage!r}.")
        if prov.get("source_type") not in VALID_SOURCE_TYPES:
            err("INVALID_SOURCE_TYPE", f"provenance.source_type '{prov.get('source_type')}' invalid.")
    else:
        err("INVALID_PROVENANCE", "provenance must be an object.")

    instruction = str(rec.get("instruction") or "")
    if len(instruction.strip()) < 10:
        err("SHORT_INSTRUCTION", "instruction must be >= 10 characters.")

    inp = rec.get("input")
    tgt = rec.get("target")
    if not isinstance(inp, dict) or not inp:
        err("INVALID_INPUT", "input must be a non-empty object.")
        inp = {}
    if not isinstance(tgt, dict) or not tgt:
        err("INVALID_TARGET", "target must be a non-empty object.")
        tgt = {}

    urls = _find_external_urls({"instruction": instruction, "input": inp, "target": tgt})
    if urls:
        err("EXTERNAL_URL_FORBIDDEN", f"Offline-safety violation, found external URL(s): {urls[:3]}")

    # Task-specific deterministic checks
    if task == "tln_extraction":
        if "raw_excerpt" not in inp or "source_exercise_count" not in inp:
            err("TLN_INPUT_INCOMPLETE", "tln_extraction requires input.raw_excerpt and input.source_exercise_count.")
        nodes = tgt.get("tln_nodes")
        if not isinstance(nodes, list) or not nodes:
            err("TLN_NODES_EMPTY", "target.tln_nodes must be a non-empty array.")
        src_cnt = inp.get("source_exercise_count")
        con_cnt = tgt.get("contract_exercise_count")
        if isinstance(src_cnt, int) and isinstance(con_cnt, int):
            if src_cnt > con_cnt:
                err(
                    "EXERCISE_COUNT_EXCEEDS_CONTRACT",
                    f"SOURCE_EXERCISE_COUNT ({src_cnt}) > CONTRACT_EXERCISE_COUNT ({con_cnt}).",
                )
        else:
            err("EXERCISE_COUNT_INVALID", "source_exercise_count and contract_exercise_count must be integers.")

    elif task == "non_leaking_hint":
        if "question" not in inp or "expected_answer" not in inp or "hint_level" not in inp:
            err("HINT_INPUT_INCOMPLETE", "non_leaking_hint requires question, expected_answer, hint_level.")
        hint_text = str(tgt.get("hint_text") or "").strip()
        if len(hint_text) < 8:
            err("HINT_TOO_SHORT", "target.hint_text must be >= 8 characters.")
        else:
            forbidden = inp.get("forbidden_spoiler_tokens") or []
            leak = _contains_answer_leak(hint_text, inp.get("expected_answer"), list(forbidden))
            if leak is not None:
                err("HINT_SPOILER_LEAK", f"Hint leaks answer/spoiler token '{leak}'.")
        if not str(tgt.get("misconception_addressed") or "").strip():
            err("HINT_MISSING_MISCONCEPTION", "target.misconception_addressed is required.")

    elif task == "lle_bilingual_adaptation":
        eng_src = str(inp.get("english_text") or "")
        eng_simple = str(tgt.get("english_simple") or "")
        hi = str(tgt.get("hindi_devanagari") or "")
        glossary = tgt.get("glossary")
        if len(eng_simple.strip()) < 5:
            err("LLE_ENG_SIMPLE_SHORT", "target.english_simple must be >= 5 characters.")
        if not DEVANAGARI_RE.search(hi):
            err("MISSING_DEVANAGARI_HI", "target.hindi_devanagari must contain Devanagari script characters.")
        if not isinstance(glossary, list) or not glossary:
            err("LLE_GLOSSARY_EMPTY", "target.glossary must be a non-empty array.")
        src_nums = set(NUMBER_RE.findall(eng_src))
        missing_nums = sorted(src_nums - set(NUMBER_RE.findall(eng_simple)))
        if missing_nums:
            warnings.append(f"L{line_no} [LLE_NUMBER_DRIFT] Numbers from input absent in english_simple: {missing_nums}")

    elif task == "widget_routing":
        wid = str(tgt.get("widget_id") or "").strip()
        wid_upper = wid.upper()
        wid_low = wid.lower()
        rationale = str(tgt.get("rationale") or "")
        if not wid:
            err("MISSING_WIDGET_ID", "target.widget_id is required.")
        elif any(p in wid_low for p in BLOCKED_TARGET_PATTERNS) or wid_upper in blocked_targets:
            err("BLOCKED_WIDGET_TARGET", f"Widget/target '{wid}' is blocked or eval-only (license/policy gate).")
        elif wid_upper not in allowed_widgets:
            warnings.append(f"L{line_no} [UNREGISTERED_WIDGET_ID] '{wid}' not in allowlist ({len(allowed_widgets)} known).")
        if len(rationale.strip()) < 10:
            err("SHORT_RATIONALE", "target.rationale must be >= 10 characters.")

    return errors, warnings


def validate_file(jsonl_path: Path, db_path: Optional[Path] = None) -> Dict[str, Any]:
    allowed, blocked = _load_db_widget_gates(db_path)
    seen_ids: Set[str] = set()
    all_errors: List[str] = []
    all_warnings: List[str] = []
    task_counts: Counter[str] = Counter()
    board_counts: Counter[str] = Counter()
    grade_counts: Counter[str] = Counter()
    total_rows = 0
    valid_rows = 0

    for line_no, raw in enumerate(jsonl_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        total_rows += 1
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as e:
            all_errors.append(f"L{line_no} [JSON_PARSE_ERROR] {e}")
            continue

        errs, warns = validate_record(rec, line_no, seen_ids, allowed, blocked)
        all_errors.extend(errs)
        all_warnings.extend(warns)
        if not errs:
            valid_rows += 1
            task_counts[str(rec.get("task"))] += 1
            prov = rec.get("provenance") or {}
            board_counts[str(prov.get("board"))] += 1
            grade_counts[str(prov.get("grade"))] += 1

    return {
        "schema_version": SCHEMA_VERSION,
        "dataset_path": str(jsonl_path),
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS" if total_rows > 0 and not all_errors else "FAIL",
        "total_rows": total_rows,
        "valid_rows": valid_rows,
        "error_count": len(all_errors),
        "warning_count": len(all_warnings),
        "by_task": dict(sorted(task_counts.items())),
        "by_board": dict(sorted(board_counts.items())),
        "by_grade": dict(sorted(grade_counts.items())),
        "errors": all_errors,
        "warnings": all_warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate AASHA 4-task QLoRA training JSONL.")
    parser.add_argument("jsonl_path", type=Path, help="Path to JSONL dataset file")
    parser.add_argument("--db-path", type=Path, default=Path(".local/aasha_unified_assets.db"), help="Optional unified asset DB for widget gate checks")
    parser.add_argument("--receipt-out", type=Path, default=None, help="Optional JSON receipt output path")
    args = parser.parse_args()

    if not args.jsonl_path.exists():
        print(f"ERROR: File not found: {args.jsonl_path}", file=sys.stderr)
        return 1

    receipt = validate_file(args.jsonl_path, db_path=args.db_path)
    out = json.dumps(receipt, indent=2, ensure_ascii=False)
    if args.receipt_out:
        args.receipt_out.parent.mkdir(parents=True, exist_ok=True)
        args.receipt_out.write_text(out, encoding="utf-8")
    print(out)
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
