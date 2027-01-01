#!/usr/bin/env python3
"""Deterministic 5-modality evaluation harness for AASHA AIOS.

Evaluates the real compiler and unified asset registry code directly against
data/eval/aasha_multimodal_eval_v1.jsonl and writes:
  manifests/MULTIMODAL_EVAL_RECEIPT.json

Metrics computed:
- exercise_recall
- contract_pass_rate
- anti_spoiler_rate
- bilingual_coverage
- offline_safety_rate
- sim_match_rate
- lle_guard_rate
- overall_pass_rate
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = REPO_ROOT / "data" / "eval" / "aasha_multimodal_eval_v1.jsonl"
RECEIPT_PATH = REPO_ROOT / "manifests" / "MULTIMODAL_EVAL_RECEIPT.json"
WM_PATH = REPO_ROOT / "src" / "aasha" / "orchestrator" / "assets" / "lle_core_wm.json"

SRC_DIR = str(REPO_ROOT / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from aasha.orchestrator.book_to_html_compiler import (
    _count_source_exercises,
    _enhance_learn_html_with_lle,
    _sanitize_external_urls,
    validate_bilingual_qa_contracts,
)
from aasha.orchestrator.unified_asset_registry import query_matching_assets

EXTERNAL_URL_RE = re.compile(r"(?:https?:)?//(?!www\.w3\.org/)[^\s\"'`<>)]+", re.IGNORECASE)


def _check_anti_spoiler(qa_items: List[Dict[str, Any]]) -> List[str]:
    """Return IDs of QA items where hint_en leaks the correct option verbatim."""
    leaked: List[str] = []
    for idx, q in enumerate(qa_items):
        qid = str(q.get("id") or f"Q{idx + 1}")
        opts = q.get("options_en") or []
        c_idx = q.get("correct_index")
        hint = str(q.get("hint_en") or "").strip().lower()
        if not hint or not isinstance(c_idx, int) or not (0 <= c_idx < len(opts)):
            continue
        ans = str(opts[c_idx]).strip().lower()
        if len(ans) >= 3 and re.search(rf"\b{re.escape(ans)}\b", hint):
            leaked.append(qid)
    return leaked


def _ratio(passed: int, total: int) -> float:
    return round(passed / total, 4) if total > 0 else 1.0


def run_eval() -> Dict[str, Any]:
    cases = [
        json.loads(line)
        for line in DATASET_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    metric_counts: Dict[str, List[int]] = {
        "exercise_recall": [0, 0],
        "contract_pass_rate": [0, 0],
        "anti_spoiler_rate": [0, 0],
        "bilingual_coverage": [0, 0],
        "offline_safety_rate": [0, 0],
        "sim_match_rate": [0, 0],
        "lle_guard_rate": [0, 0],
    }

    failures: List[Dict[str, Any]] = []
    passed_total = 0

    for c in cases:
        cid = c["case_id"]
        ctype = c["check_type"]
        inp = c["input"]
        exp = c["expected"]
        ok = False
        reason = ""

        if ctype == "exercise_count":
            got = _count_source_exercises(inp["text"])
            want = exp["exact_count"]
            ok = got == want
            reason = "" if ok else f"expected={want} got={got}"
            metric_counts["exercise_recall"][1] += 1
            if ok:
                metric_counts["exercise_recall"][0] += 1

        elif ctype == "bilingual_qa_contract":
            res = validate_bilingual_qa_contracts(
                inp["qa_items"],
                source_exercise_count=inp.get("source_exercise_count", 0),
            )
            want_pass = exp["contract_passed"]
            ok = bool(res["passed"]) == want_pass
            if ok and exp.get("require_error_contains"):
                needle = exp["require_error_contains"]
                ok = any(needle in err for err in res.get("errors", []))
                if not ok:
                    reason = f"missing expected error substring {needle!r} in {res.get('errors')}"
            elif not ok:
                reason = f"contract passed={res['passed']} errors={res.get('errors')}"

            metric_counts["contract_pass_rate"][1] += 1
            if ok:
                metric_counts["contract_pass_rate"][0] += 1

            if exp.get("require_bilingual"):
                qa_items = inp["qa_items"]
                bilingual_ok = all(
                    bool(str(q.get("en") or "").strip())
                    and bool(str(q.get("hi") or "").strip())
                    and len(q.get("options_hi") or []) == len(q.get("options_en") or [])
                    for q in qa_items
                )
                metric_counts["bilingual_coverage"][1] += 1
                if bilingual_ok:
                    metric_counts["bilingual_coverage"][0] += 1
                elif ok:
                    ok = False
                    reason = "incomplete bilingual EN/HI QA fields"

            if exp.get("require_no_spoiler"):
                leaked = _check_anti_spoiler(inp["qa_items"])
                metric_counts["anti_spoiler_rate"][1] += 1
                if not leaked:
                    metric_counts["anti_spoiler_rate"][0] += 1
                elif ok:
                    ok = False
                    reason = f"spoiler leaked in hint for: {leaked}"

        elif ctype == "anti_spoiler":
            leaked = _check_anti_spoiler(inp["qa_items"])
            should_flag = exp["should_flag_spoiler"]
            # Also verify whether compiler validator itself flags spoiler!
            val_res = validate_bilingual_qa_contracts(inp["qa_items"], source_exercise_count=0)
            compiler_flagged = any("SPOILER" in e.upper() or "HINT" in e.upper() for e in val_res.get("errors", []))
            ok = (bool(leaked) == should_flag) and (compiler_flagged if should_flag else not compiler_flagged)
            if not ok:
                reason = (
                    f"detector_leaked={leaked} compiler_flagged_spoiler={compiler_flagged} "
                    f"compiler_errors={val_res.get('errors')}"
                )
            metric_counts["anti_spoiler_rate"][1] += 1
            if ok:
                metric_counts["anti_spoiler_rate"][0] += 1

        elif ctype == "asset_db_match":
            hits = query_matching_assets(inp["query"], limit=inp.get("limit", 5))
            needle = exp["expected_title_or_id_contains"].lower()
            matched = any(
                needle in (h.get("title", "") + " " + h.get("asset_id", "")).lower()
                for h in hits
            )
            ok = len(hits) >= exp["min_matches"] and matched
            if not ok:
                reason = f"hits={[h['title'] for h in hits]} missing substring={needle!r}"
            metric_counts["sim_match_rate"][1] += 1
            if ok:
                metric_counts["sim_match_rate"][0] += 1

        elif ctype == "url_sanitize":
            out_html = _sanitize_external_urls(inp["html"])
            bad_left = [s for s in exp.get("must_strip", []) if s in out_html]
            missing_keep = [s for s in exp.get("must_keep", []) if s not in out_html]
            ok = not bad_left and not missing_keep
            if not ok:
                reason = f"bad_left={bad_left} missing_keep={missing_keep} out={out_html!r}"
            metric_counts["offline_safety_rate"][1] += 1
            if ok:
                metric_counts["offline_safety_rate"][0] += 1

        elif ctype == "html_prototype_offline_audit":
            fpath = Path(inp["path"])
            raw = fpath.read_text(encoding="utf-8", errors="ignore")
            size_b = fpath.stat().st_size
            # Ignore inline JS string literals of schemas/namespaces, check src/href/url attributes
            attr_urls = re.findall(
                r'(?:src|href)\s*=\s*["\']((?:https?:)?//(?!www\.w3\.org/)[^"\']+)["\']',
                raw,
                flags=re.IGNORECASE,
            )
            ok = size_b <= exp["max_bytes"] and len(attr_urls) <= exp["max_external_urls"]
            if not ok:
                reason = f"size_bytes={size_b} external_attr_urls={attr_urls[:5]}"
            metric_counts["offline_safety_rate"][1] += 1
            if ok:
                metric_counts["offline_safety_rate"][0] += 1

        elif ctype == "lle_wm_lookup":
            wm = json.loads(WM_PATH.read_text(encoding="utf-8"))
            words = inp["words"]
            found = [
                w for w in words
                if w in wm and isinstance(wm[w], list) and len(wm[w]) >= 2 and wm[w][0] and wm[w][1]
            ]
            cov = _ratio(len(found), len(words))
            ok = cov >= exp["min_coverage"]
            if not ok:
                reason = f"coverage={cov} found={len(found)}/{len(words)}"
            metric_counts["bilingual_coverage"][1] += 1
            if ok:
                metric_counts["bilingual_coverage"][0] += 1

        elif ctype == "lle_html_guard_audit":
            raw = Path(inp["path"]).read_text(encoding="utf-8", errors="ignore")
            missing = [s for s in exp["require_substrings"] if s not in raw]
            ok = not missing
            if not ok:
                reason = f"missing required LLE tokens: {missing}"
            metric_counts["lle_guard_rate"][1] += 1
            if ok:
                metric_counts["lle_guard_rate"][0] += 1

        elif ctype == "compiler_lle_inject_audit":
            out_html = _enhance_learn_html_with_lle(
                inp["html"], inp["spec"], inp["chapter_id"], inp["title"]
            )
            missing = [s for s in exp["require_substrings"] if s not in out_html]
            has_hi_guard = True
            has_wrap_guard = True
            if exp.get("require_gopt_guard_in_attach_hi"):
                m_hi = re.search(r"function attachHiToggles\(\)\{.*?\n  \}", out_html, re.S)
                hi_body = m_hi.group(0) if m_hi else ""
                has_hi_guard = ".gopt,.opt,button" in hi_body
            if exp.get("require_gopt_guard_in_wrap_words"):
                m_wr = re.search(r"function wrapWords\(el\)\{.*?\n  \}", out_html, re.S)
                wr_body = m_wr.group(0) if m_wr else ""
                has_wrap_guard = ".gopt,.opt,button" in wr_body

            ok = not missing and has_hi_guard and has_wrap_guard
            if not ok:
                reason = (
                    f"missing={missing} has_hi_guard={has_hi_guard} has_wrap_guard={has_wrap_guard}"
                )
            metric_counts["lle_guard_rate"][1] += 1
            if ok:
                metric_counts["lle_guard_rate"][0] += 1

        else:
            ok = False
            reason = f"unknown check_type={ctype}"

        if ok:
            passed_total += 1
        else:
            failures.append({
                "case_id": cid,
                "modality": c["modality"],
                "check_type": ctype,
                "provenance": c["provenance"],
                "reason": reason,
            })

    metrics = {k: _ratio(v[0], v[1]) for k, v in metric_counts.items()}
    metric_fractions = {k: f"{v[0]}/{v[1]}" for k, v in metric_counts.items()}

    receipt = {
        "schema_version": "aasha.multimodal_eval_receipt.v1",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(DATASET_PATH.relative_to(REPO_ROOT)),
        "total_cases": len(cases),
        "passed_cases": passed_total,
        "failed_cases": len(failures),
        "overall_pass_rate": _ratio(passed_total, len(cases)),
        "metrics": metrics,
        "metric_fractions": metric_fractions,
        "failures": failures,
    }
    RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    receipt = run_eval()
    print(f"Eval: {receipt['passed_cases']}/{receipt['total_cases']} PASS ({receipt['overall_pass_rate']*100:.1f}%)")
    print("Metrics:", json.dumps(receipt["metric_fractions"], sort_keys=True))
    if receipt["failures"]:
        print("Failures:")
        for f in receipt["failures"]:
            print(f"  - [{f['modality']}] {f['case_id']}: {f['reason']}")


if __name__ == "__main__":
    main()
