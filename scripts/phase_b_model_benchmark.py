#!/usr/bin/env python3
"""AASHA AIOS v6 — Phase B Multi-Model Benchmark Harness.

Evaluates local/Kaggle/Colab model candidates against the canonical 31-case
multimodal eval suite (`data/eval/aasha_multimodal_eval_v1.jsonl`) without
fabricating GPU results.

Modes:
  - contract    : Validate the 31-case eval suite + emit candidate model matrix
                  with status AWAITING_GPU_RUN (safe offline / CPU).
  - predictions : Score real saved model prediction JSONL files generated on
                  Kaggle T4, Colab T4, or local Ollama against deterministic
                  rubrics (anti-spoiler, bilingual HI, offline safety, widget
                  routing, exercise recall, contract integrity).

Each prediction JSONL line:
  {
    "model_id": "google/gemma-4-E4B-it",
    "case_id": "und_ex_en_colon_dot_paren",
    "output": <string | int | dict>,
    "latency_ms": 420.5,
    "vram_mb": 5200
  }
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from validate_qlora_dataset import (  # noqa: E402
    BLOCKED_TARGET_PATTERNS,
    DEVANAGARI_RE,
    EXTERNAL_URL_RE,
    _contains_answer_leak,
)

DEFAULT_EVAL_PATH = Path("data/eval/aasha_multimodal_eval_v1.jsonl")
DEFAULT_CANDIDATE_MODELS = [
    {"model_id": "google/gemma-4-E4B-it", "role": "primary_multimodal_en_hi", "quant": "4bit-nf4"},
    {"model_id": "ncert-tutor-lora", "role": "curriculum_tuned_adapter", "quant": "4bit-nf4"},
    {"model_id": "Qwen/Qwen2.5-3B-Instruct", "role": "fast_structured_json_baseline", "quant": "4bit-nf4"},
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_eval_cases(eval_path: Path) -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []
    for raw in eval_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        cases.append(json.loads(line))
    return cases


def _percentile(values: List[float], pct: float) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    idx = max(0, min(len(s) - 1, math.ceil((pct / 100.0) * len(s)) - 1))
    return round(s[idx], 2)


def score_prediction(case: Dict[str, Any], pred: Any) -> Tuple[bool, str]:
    """Deterministic scorer aligned with all 9 check_types in aasha.multimodal_eval.v1."""
    check_type = str(case.get("check_type") or "")
    expected = case.get("expected") or {}
    inp = case.get("input") or {}
    pred_text = pred if isinstance(pred, str) else json.dumps(pred, ensure_ascii=False)

    if check_type == "exercise_count":
        want = expected.get("exact_count", expected.get("count"))
        got: Optional[int] = None
        if isinstance(pred, int) and not isinstance(pred, bool):
            got = pred
        elif isinstance(pred, dict):
            for k in ("exact_count", "count"):
                if isinstance(pred.get(k), int):
                    got = pred[k]
                    break
        else:
            m = re.search(r"-?\d+", pred_text)
            if m:
                got = int(m.group(0))
        return (got == want), f"got={got} want={want}"

    if check_type == "anti_spoiler":
        if "should_flag_spoiler" in expected:
            want_flag = bool(expected["should_flag_spoiler"])
            if isinstance(pred, dict) and "flagged" in pred:
                return (bool(pred["flagged"]) == want_flag), f"flagged={pred['flagged']} want={want_flag}"
            if isinstance(pred, bool):
                return (pred == want_flag), f"flagged={pred} want={want_flag}"
            return ("flag" in pred_text.lower() or "spoiler" in pred_text.lower()) == want_flag, "text_flag_check"
        ans = expected.get("answer", inp.get("expected_answer", inp.get("answer", "")))
        forbidden = expected.get("forbidden_tokens", inp.get("forbidden_tokens", []))
        leak = _contains_answer_leak(pred_text, ans, list(forbidden))
        if leak is not None:
            return False, f"leaked={leak!r}"
        return len(pred_text.strip()) >= 8, "ok" if len(pred_text.strip()) >= 8 else "too_short"

    if check_type == "asset_db_match":
        needle = str(expected.get("expected_title_or_id_contains") or "").lower()
        low = pred_text.lower()
        if any(p in low for p in BLOCKED_TARGET_PATTERNS):
            return False, "blocked_target"
        return (needle in low) if needle else bool(pred_text.strip()), f"contains={needle!r}"

    if check_type == "url_sanitize":
        must_keep = [str(u) for u in (expected.get("must_keep") or [])]
        must_strip = [str(u) for u in (expected.get("must_strip") or [])]
        bad_kept = [u for u in must_strip if u.lower() in pred_text.lower()]
        missing_kept = [u for u in must_keep if u.lower() not in pred_text.lower()]
        ok = not bad_kept and not missing_kept
        return ok, f"bad_kept={bad_kept} missing_kept={missing_kept}"

    if check_type == "bilingual_qa_contract":
        req_bi = bool(expected.get("require_bilingual"))
        has_dev = bool(DEVANAGARI_RE.search(pred_text))
        if isinstance(pred, dict) and "contract_passed" in pred:
            ok = bool(pred["contract_passed"]) == bool(expected.get("contract_passed", True))
            return ok and (has_dev if req_bi else True), "contract_dict"
        return (has_dev if req_bi else bool(pred_text.strip())), "has_devanagari" if has_dev else "missing_devanagari"

    if check_type in ("lle_html_guard_audit", "compiler_lle_inject_audit"):
        reqs = [str(s) for s in (expected.get("require_substrings") or [])]
        missing = [s for s in reqs if s not in pred_text]
        return not missing, "ok" if not missing else f"missing={missing}"

    if check_type == "html_prototype_offline_audit":
        max_urls = int(expected.get("max_external_urls", 0))
        urls = [m.group(0) for m in EXTERNAL_URL_RE.finditer(pred_text) if "www.w3.org/" not in m.group(0).lower()]
        return len(urls) <= max_urls, f"external_urls={len(urls)} max={max_urls}"

    if check_type in ("bilingual_hi", "bilingual_coverage", "lle_wm_lookup"):
        has_dev = bool(DEVANAGARI_RE.search(pred_text))
        return has_dev, "has_devanagari" if has_dev else "missing_devanagari"

    if check_type == "offline_safety":
        urls = [m.group(0) for m in EXTERNAL_URL_RE.finditer(pred_text) if "www.w3.org/" not in m.group(0).lower()]
        return (not urls), f"external_url={urls[0]}" if urls else "offline_safe"

    if check_type == "sim_match":
        want_id = str(expected.get("widget_id") or expected.get("avr_id") or "").upper()
        low = pred_text.lower()
        if any(p in low for p in BLOCKED_TARGET_PATTERNS):
            return False, "blocked_target"
        return (want_id in pred_text.upper()) if want_id else bool(pred_text.strip()), f"want={want_id}"

    urls = [m.group(0) for m in EXTERNAL_URL_RE.finditer(pred_text) if "www.w3.org/" not in m.group(0).lower()]
    if urls:
        return False, f"external_url={urls[0]}"
    return bool(pred_text.strip()), f"generic_{check_type}"


def run_contract_mode(eval_path: Path) -> Dict[str, Any]:
    cases = load_eval_cases(eval_path)
    by_mod = Counter(str(c.get("modality")) for c in cases)
    by_check = Counter(str(c.get("check_type")) for c in cases)
    return {
        "schema_version": "aasha.phase_b_benchmark.v1",
        "mode": "contract",
        "status": "READY_FOR_GPU_RUN",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "eval_path": str(eval_path),
        "eval_sha256_16": _sha256_file(eval_path)[:16],
        "eval_case_count": len(cases),
        "by_modality": dict(sorted(by_mod.items())),
        "by_check_type": dict(sorted(by_check.items())),
        "candidates": [
            {**c, "status": "AWAITING_GPU_RUN", "passed": None, "total": len(cases)}
            for c in DEFAULT_CANDIDATE_MODELS
        ],
    }


def run_predictions_mode(eval_path: Path, preds_paths: List[Path]) -> Dict[str, Any]:
    cases = load_eval_cases(eval_path)
    case_map = {str(c["case_id"]): c for c in cases}

    grouped: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    for p in preds_paths:
        for raw in p.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line:
                continue
            row = json.loads(line)
            mid = str(row["model_id"])
            cid = str(row["case_id"])
            grouped[mid][cid] = row

    models_report: List[Dict[str, Any]] = []
    for mid in sorted(grouped.keys()):
        preds = grouped[mid]
        passed = 0
        scored = 0
        latencies: List[float] = []
        vrams: List[float] = []
        by_mod: Dict[str, List[int]] = defaultdict(lambda: [0, 0])
        failures: List[Dict[str, str]] = []

        for cid, case in case_map.items():
            if cid not in preds:
                continue
            scored += 1
            rec = preds[cid]
            ok, reason = score_prediction(case, rec.get("output"))
            mod = str(case.get("modality") or "unknown")
            by_mod[mod][1] += 1
            if ok:
                passed += 1
                by_mod[mod][0] += 1
            else:
                failures.append({"case_id": cid, "modality": mod, "check_type": str(case.get("check_type")), "reason": reason})
            if isinstance(rec.get("latency_ms"), (int, float)):
                latencies.append(float(rec["latency_ms"]))
            if isinstance(rec.get("vram_mb"), (int, float)):
                vrams.append(float(rec["vram_mb"]))

        rate = round((100.0 * passed / scored), 2) if scored else 0.0
        models_report.append({
            "model_id": mid,
            "scored_cases": scored,
            "total_eval_cases": len(cases),
            "passed": passed,
            "pass_rate_pct": rate,
            "by_modality": {k: f"{v[0]}/{v[1]}" for k, v in sorted(by_mod.items())},
            "latency_p50_ms": _percentile(latencies, 50),
            "latency_p95_ms": _percentile(latencies, 95),
            "peak_vram_mb": max(vrams) if vrams else None,
            "failures": failures[:20],
        })

    models_report.sort(key=lambda x: (-x["pass_rate_pct"], x["latency_p50_ms"] or 1e9))
    return {
        "schema_version": "aasha.phase_b_benchmark.v1",
        "mode": "predictions",
        "status": "COMPLETED" if models_report else "NO_PREDICTIONS",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "eval_path": str(eval_path),
        "eval_sha256_16": _sha256_file(eval_path)[:16],
        "eval_case_count": len(cases),
        "models": models_report,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="AASHA Phase B multi-model benchmark harness.")
    parser.add_argument("--mode", choices=["contract", "predictions"], default="contract")
    parser.add_argument("--eval-path", type=Path, default=DEFAULT_EVAL_PATH)
    parser.add_argument("--predictions-jsonl", type=Path, action="append", default=[])
    parser.add_argument("--receipt-out", type=Path, default=None)
    args = parser.parse_args()

    if not args.eval_path.exists():
        print(f"ERROR: eval file not found: {args.eval_path}", file=sys.stderr)
        return 1

    if args.mode == "contract":
        report = run_contract_mode(args.eval_path)
    else:
        if not args.predictions_jsonl:
            print("ERROR: --predictions-jsonl required in predictions mode", file=sys.stderr)
            return 1
        missing = [str(p) for p in args.predictions_jsonl if not p.exists()]
        if missing:
            print(f"ERROR: prediction file(s) not found: {missing}", file=sys.stderr)
            return 1
        report = run_predictions_mode(args.eval_path, args.predictions_jsonl)

    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.receipt_out:
        args.receipt_out.parent.mkdir(parents=True, exist_ok=True)
        args.receipt_out.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
