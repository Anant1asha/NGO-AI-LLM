#!/usr/bin/env python3
"""
AASHA AIOS v6 — Real Build-Test-Gate-Compare Cycle Runner (Non-Dummy)

Executes a single verified end-to-end cycle on a real textbook PDF:
  1. Build: book_to_html_compiler.py (Arena + Learning HTML5 with LLE) + aasha_lean_5stage_compiler.mjs (.kpack v2)
  2. Gate:  verify-gate.mjs on both Arena HTML5 and staged .kpack v2 (fail closed)
  3. Compare: Diff against previous cycle in cycle_ledger.jsonl (BASELINE | IMPROVED | PARITY | REGRESSED)
  4. Stage: Copy Arena + Learning + .kpack + review_manifest.json into HITL_REVIEW_QUEUE/ (PENDING_REVIEW)
  5. Emit:  Idempotent *.delta.jsonl record with SHA-256 checksums for Drive-bus / n8n / SQLite reconciliation
  6. Notify: Optional real HTTP POST to N8N_WEBHOOK_URL (never fakes success when unset)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_previous_cycle(ledger_path: Path, chapter_id: str) -> Optional[Dict[str, Any]]:
    if not ledger_path.exists():
        return None
    prev: Optional[Dict[str, Any]] = None
    for line in ledger_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("chapter_id") == chapter_id:
            prev = rec
    return prev


def compare_cycle_metrics(current: Dict[str, Any], previous: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not previous:
        return {"status": "BASELINE", "deltas": {}}

    cur_m = current.get("metrics", {})
    prv_m = previous.get("metrics", {})
    deltas: Dict[str, Any] = {}
    for key in (
        "figures_count",
        "source_exercise_count",
        "contract_exercise_count",
        "kpack_question_count",
        "tln_nodes",
        "arena_bytes",
        "learn_bytes",
        "kpack_bytes",
    ):
        if key in cur_m and key in prv_m:
            deltas[key] = int(cur_m[key]) - int(prv_m[key])

    regressed = (
        not cur_m.get("all_gates_ok", False)
        or deltas.get("contract_exercise_count", 0) < 0
        or deltas.get("kpack_question_count", 0) < 0
        or deltas.get("figures_count", 0) < 0
    )
    improved = (
        (cur_m.get("all_gates_ok", False) and not prv_m.get("all_gates_ok", False))
        or deltas.get("contract_exercise_count", 0) > 0
        or deltas.get("kpack_question_count", 0) > 0
        or deltas.get("figures_count", 0) > 0
        or deltas.get("tln_nodes", 0) > 0
    )

    if regressed:
        status = "REGRESSED"
    elif improved:
        status = "IMPROVED"
    else:
        status = "PARITY"

    return {"status": status, "previous_cycle_id": previous.get("cycle_id"), "deltas": deltas}


def notify_n8n_webhook(webhook_url: str, payload: Dict[str, Any], api_key: str = "") -> Dict[str, Any]:
    if not webhook_url:
        return {"sent": False, "reason": "N8N_WEBHOOK_URL_NOT_CONFIGURED"}
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["X-N8N-API-KEY"] = api_key
    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"sent": True, "http_status": resp.status}
    except Exception as exc:
        return {"sent": False, "reason": str(exc)}


def run_cycle(
    *,
    pdf_path: Path,
    chapter_id: str,
    title: str,
    subject: str,
    grade: int,
    board: str,
    out_dir: Path,
    hitl_dir: Path,
    ledger_path: Path,
    repo_root: Path = REPO_ROOT,
    n8n_webhook_url: str = "",
    n8n_api_key: str = "",
) -> Dict[str, Any]:
    pdf_path = pdf_path.resolve()
    if not pdf_path.exists():
        raise FileNotFoundError(f"Source PDF not found: {pdf_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    hitl_dir.mkdir(parents=True, exist_ok=True)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)

    now = datetime.now(timezone.utc)
    cycle_id = f"cyc-{chapter_id}-{now.strftime('%Y%m%dT%H%M%SZ')}"
    pdf_sha = sha256_file(pdf_path)

    # 1. Build HTML5 (Arena + Learning with LLE)
    env = {**os.environ, "PYTHONPATH": str(repo_root / "src")}
    html_raw = subprocess.check_output(
        [
            sys.executable,
            str(repo_root / "src/aasha/orchestrator/book_to_html_compiler.py"),
            "--title", title,
            "--subject", subject,
            "--grade", str(grade),
            "--board", board,
            "--input", str(pdf_path),
            "--output-dir", str(out_dir),
        ],
        cwd=str(repo_root),
        env=env,
        text=True,
    ).strip()
    html_res = json.loads(html_raw.splitlines()[-1])

    arena_path = Path(html_res["arena_html"])
    learn_path = Path(html_res["learn_html"])

    # 2. Build companion .kpack v2 (PENDING_REVIEW)
    kpack_raw = subprocess.check_output(
        [
            "node",
            str(repo_root / "scripts/aasha_lean_5stage_compiler.mjs"),
            "--chapter-id", chapter_id,
            "--title", title,
            "--subject", subject,
            "--grade", str(grade),
            "--board", board,
            "--input", str(pdf_path),
            "--out-dir", str(out_dir),
            "--hitl-dir", str(hitl_dir),
        ],
        cwd=str(repo_root),
        text=True,
    ).strip()
    kpack_res = json.loads(kpack_raw)
    staged_kpack = Path(kpack_res["staged_kpack_path"])
    kpack_data = json.loads(staged_kpack.read_text(encoding="utf-8"))

    # 3. Verify Gates (fail closed)
    arena_gate = json.loads(
        subprocess.check_output(
            ["node", str(repo_root / "scripts/verify-gate.mjs"), str(arena_path)],
            cwd=str(repo_root),
            text=True,
        ).strip()
    )
    kpack_gate = json.loads(
        subprocess.check_output(
            ["node", str(repo_root / "scripts/verify-gate.mjs"), "--kpack", str(staged_kpack)],
            cwd=str(repo_root),
            text=True,
        ).strip()
    )

    # 4. Stage Arena + Learning into HITL_REVIEW_QUEUE/
    staged_arena = hitl_dir / arena_path.name
    staged_learn = hitl_dir / learn_path.name
    shutil.copy2(arena_path, staged_arena)
    shutil.copy2(learn_path, staged_learn)

    all_gates_ok = bool(
        arena_gate.get("ok")
        and kpack_gate.get("ok")
        and html_res.get("assessment_contract_passed", False)
        and html_res.get("zero_external_urls", False)
        and html_res.get("under_20mib", False)
    )

    metrics = {
        "figures_count": int(html_res.get("figures_count", 0)),
        "source_page_count": int(kpack_data.get("source_page_count", 0)),
        "source_exercise_count": int(html_res.get("source_exercise_count", 0)),
        "contract_exercise_count": int(html_res.get("contract_exercise_count", 0)),
        "kpack_question_count": len(kpack_data.get("diagnostic_questions", [])),
        "tln_nodes": len(kpack_data.get("tln_nodes", [])),
        "arena_bytes": arena_path.stat().st_size,
        "learn_bytes": learn_path.stat().st_size,
        "kpack_bytes": staged_kpack.stat().st_size,
        "arena_gate_ok": bool(arena_gate.get("ok")),
        "kpack_gate_ok": bool(kpack_gate.get("ok")),
        "assessment_contract_passed": bool(html_res.get("assessment_contract_passed")),
        "all_gates_ok": all_gates_ok,
    }

    previous = load_previous_cycle(ledger_path, chapter_id)
    record: Dict[str, Any] = {
        "schema_version": "2.0.0",
        "cycle_id": cycle_id,
        "chapter_id": chapter_id,
        "title": title,
        "subject": subject,
        "grade": grade,
        "board": board,
        "release_status": "PENDING_REVIEW",
        "recorded_at_utc": now.isoformat(),
        "idempotency_key": hashlib.sha256(f"{chapter_id}|{pdf_sha}|{staged_kpack.stat().st_size}".encode()).hexdigest(),
        "artifacts": {
            "source_pdf": pdf_path.name,
            "source_pdf_sha256": pdf_sha,
            "arena_html": staged_arena.name,
            "arena_sha256": sha256_file(staged_arena),
            "learn_html": staged_learn.name,
            "learn_sha256": sha256_file(staged_learn),
            "kpack_file": staged_kpack.name,
            "kpack_sha256": sha256_file(staged_kpack),
            "review_manifest": Path(kpack_res["review_manifest_path"]).name,
        },
        "metrics": metrics,
    }
    record["comparison"] = compare_cycle_metrics(record, previous)

    # 5. Append to cycle ledger & emit *.delta.jsonl
    with ledger_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    delta_path = out_dir / f"{chapter_id}.delta.jsonl"
    delta_path.write_text(json.dumps(record) + "\n", encoding="utf-8")

    # 6. Optional real n8n webhook notification
    record["n8n_notification"] = notify_n8n_webhook(n8n_webhook_url, record, api_key=n8n_api_key)
    record["delta_jsonl_path"] = str(delta_path)
    return record


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Run a real AASHA v6 Build-Gate-Compare cycle on a textbook PDF.")
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--chapter-id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--subject", default="math")
    ap.add_argument("--grade", type=int, default=6)
    ap.add_argument("--board", default="NCERT")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--hitl-dir", required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--n8n-webhook", default=os.environ.get("N8N_WEBHOOK_URL", ""))
    args = ap.parse_args(argv)

    res = run_cycle(
        pdf_path=Path(args.pdf),
        chapter_id=args.chapter_id,
        title=args.title,
        subject=args.subject,
        grade=args.grade,
        board=args.board,
        out_dir=Path(args.out_dir),
        hitl_dir=Path(args.hitl_dir),
        ledger_path=Path(args.ledger),
        n8n_webhook_url=args.n8n_webhook,
        n8n_api_key=os.environ.get("N8N_API_KEY", ""),
    )
    print(json.dumps(res, indent=2))
    return 0 if res["metrics"]["all_gates_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
