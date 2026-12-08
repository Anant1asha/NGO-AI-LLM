"""
G77: Offline Teacher PDF Job Worker Runner & Status Stream
Executes queued studio_pdf_jobs from SQLite / Aasha Studio through
`compile_book_to_html_modules` (aasha.orchestrator.book_to_html_compiler),
producing ONE certified unified Book HTML5 module (<= 20 MiB, 0 external
URLs) verified by `scripts/verify-gate.mjs` and `qa/run_qa.js --mode unified`.
Fails closed on missing/unreadable/scanned/gate-failed inputs.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from aasha.orchestrator.book_to_html_compiler import compile_book_to_html_modules

MAX_CHILD_HTML_BYTES = 20_971_520
LEARNED_WM_RE = re.compile(r"(?:window\.)?WM\d*\s*=\s*\{", re.DOTALL)


def execute_pdf_job_through_7agent_pipeline(
    repo_root: Path,
    job_id: str,
    pdf_path: Path,
    subject: str = "science",
    grade: int = 8,
    output_dir: Path | None = None,
    board: str = "NCERT",
    book_text: str | None = None,
) -> Dict[str, Any]:
    pipeline_root = repo_root / "Aasha-AI" / "aasha-pipeline-with-master-json"
    work_dir = output_dir or (pipeline_root / "output" / "g77_studio_jobs" / job_id)
    work_dir.mkdir(parents=True, exist_ok=True)

    chapter_id = re.sub(r"[^A-Za-z0-9_-]+", "_", pdf_path.stem).upper()
    title = pdf_path.stem.replace("_", " ").replace("-", " ").strip().title() or chapter_id

    if not book_text and not pdf_path.exists():
        return {
            "ok": False,
            "job_id": job_id,
            "status": "INPUT_MISSING",
            "error": f"PDF not found: {pdf_path}",
            "chapter_id": chapter_id,
            "unified_html": "",
            "html_path": "",
            "learn_html": "",
            "arena_html": "",
            "learn_html_path": "",
            "arena_html_path": "",
            "learn_size_bytes": 0,
            "arena_size_bytes": 0,
            "within_20mib_child_cap": False,
            "zero_external_urls": False,
            "verify_gate_passed": False,
            "qa_passed": False,
            "qa_checks_passed": 0,
            "wm_count": 0,
            "input_pdf_sha256": "",
            "output_html_sha256": "",
            "ambiguous_keys": [],
            "teacher_review_queue": [],
            "modules": [],
            "stage_log": [{"stage": "BookToHtmlCompiler", "status": "INPUT_MISSING", "chapter_id": chapter_id}],
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        }

    try:
        compiled = compile_book_to_html_modules(
            input_path=pdf_path if pdf_path.exists() else None,
            book_text=book_text,
            title=title,
            subject=subject,
            grade=int(grade),
            board=board,
            chapter_id=chapter_id,
            output_dir=work_dir,
            repo_root=repo_root,
        )
    except Exception as exc:
        return {
            "ok": False,
            "job_id": job_id,
            "status": "EXTRACTION_FAILED",
            "error": str(exc),
            "chapter_id": chapter_id,
            "unified_html": "",
            "html_path": "",
            "learn_html": "",
            "arena_html": "",
            "learn_html_path": "",
            "arena_html_path": "",
            "learn_size_bytes": 0,
            "arena_size_bytes": 0,
            "within_20mib_child_cap": False,
            "zero_external_urls": False,
            "verify_gate_passed": False,
            "qa_passed": False,
            "qa_checks_passed": 0,
            "wm_count": 0,
            "input_pdf_sha256": "",
            "output_html_sha256": "",
            "ambiguous_keys": [],
            "teacher_review_queue": [],
            "modules": [],
            "stage_log": [{"stage": "BookToHtmlCompiler", "status": "FAILED", "error": str(exc)}],
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        }

    unified_str = str(compiled.get("unified_html") or compiled.get("html_path") or "")
    unified_out = Path(unified_str) if unified_str else None
    unified_bytes = unified_out.stat().st_size if (unified_out and unified_out.exists()) else 0

    qa_report = compiled.get("qa_report") or {}
    qa_checks_passed = int(qa_report.get("checks_passed", 0))
    qa_passed = bool(compiled.get("qa_passed"))
    verify_gate_passed = bool(compiled.get("verify_gate_passed"))
    within_20mib = bool(compiled.get("under_20mib"))
    compiled_ok = bool(compiled.get("ok"))

    teacher_review_queue = list(compiled.get("teacher_review_queue") or [])
    ambiguous_keys = list(compiled.get("ambiguous_keys") or [])
    raw_status = str(compiled.get("status") or "")

    # Fail-closed inputs report before the module/size gates, which have no modules to judge.
    if raw_status in ("INPUT_MISSING", "OCR_REQUIRED", "EXTRACTION_FAILED"):
        return {
            "ok": False,
            "job_id": job_id,
            "status": raw_status,
            "error": compiled.get("error", ""),
            "chapter_id": compiled.get("chapter_id", chapter_id),
            "unified_html": "",
            "html_path": "",
            "learn_html": "",
            "arena_html": "",
            "learn_html_path": "",
            "arena_html_path": "",
            "learn_size_bytes": 0,
            "arena_size_bytes": 0,
            "within_20mib_child_cap": False,
            "zero_external_urls": False,
            "verify_gate_passed": False,
            "qa_passed": False,
            "qa_checks_passed": 0,
            "wm_count": 0,
            "input_pdf_sha256": str(compiled.get("input_pdf_sha256", "")),
            "output_html_sha256": "",
            "ambiguous_keys": ambiguous_keys,
            "teacher_review_queue": teacher_review_queue,
            "modules": [],
            "stage_log": [{"stage": "BookToHtmlCompiler", "status": raw_status, "chapter_id": chapter_id}],
            "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        }

    if not compiled_ok or not verify_gate_passed or not qa_passed or not within_20mib:
        if raw_status in ("INPUT_MISSING", "OCR_REQUIRED", "EXTRACTION_FAILED", "GATE_FAILED", "QA_FAILED", "SIZE_LIMIT_EXCEEDED"):
            final_status = raw_status
        elif not verify_gate_passed:
            final_status = "GATE_FAILED"
        elif not qa_passed:
            final_status = "QA_FAILED"
        else:
            final_status = "EXTRACTION_FAILED"
        overall_ok = False
    elif teacher_review_queue or raw_status == "NEEDS_TEACHER_REVIEW":
        final_status = "NEEDS_TEACHER_REVIEW"
        overall_ok = True
    else:
        final_status = "COMPILED_READY"
        overall_ok = True

    stage_log: List[Dict[str, str]] = [
        {"stage": "BookToHtmlCompiler", "status": "DONE" if compiled_ok else final_status, "chapter_id": chapter_id},
        {"stage": "VerifyGateMjs", "status": "DONE" if verify_gate_passed else "FAILED"},
        {"stage": "RunQaJs", "status": "DONE" if qa_passed else "FAILED", "checks_passed": str(qa_checks_passed)},
    ]

    # The embedded bilingual dictionary (WM/WM2 literals) lives in the Learn module.
    wm_count = int(compiled.get("wm_count", 0))
    if not wm_count:
        learn_path = Path(str(compiled.get("learn_html") or ""))
        if learn_path.is_file():
            learned_text = learn_path.read_text(encoding="utf-8", errors="ignore")
            wm_keys = set()
            decoder = json.JSONDecoder()
            for match in LEARNED_WM_RE.finditer(learned_text):
                try:
                    obj, _ = decoder.raw_decode(learned_text, match.end() - 1)
                except ValueError:
                    continue
                if isinstance(obj, dict):
                    wm_keys.update(obj.keys())
            wm_count = len(wm_keys)

    return {
        "ok": overall_ok,
        "job_id": job_id,
        "status": final_status,
        "error": compiled.get("error", ""),
        "chapter_id": compiled.get("chapter_id", chapter_id),
        "unified_html": unified_str,
        "html_path": unified_str,
        "learn_html": unified_str,
        "arena_html": unified_str,
        "learn_html_path": unified_str,
        "arena_html_path": unified_str,
        "learn_size_bytes": unified_bytes,
        "arena_size_bytes": unified_bytes,
        "within_20mib_child_cap": within_20mib,
        "zero_external_urls": bool(compiled.get("zero_external_urls")),
        "verify_gate_passed": verify_gate_passed,
        "qa_passed": qa_passed,
        "qa_checks_passed": qa_checks_passed,
        "wm_count": wm_count,
        "input_pdf_sha256": str(compiled.get("input_pdf_sha256", "")),
        "output_html_sha256": str(compiled.get("output_html_sha256", "")),
        "ambiguous_keys": ambiguous_keys,
        "teacher_review_queue": teacher_review_queue,
        "modules": compiled.get("modules", []),
        "stage_log": stage_log,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
    }
