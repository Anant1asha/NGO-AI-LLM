"""Bulk Deep HTML Comparison & Quality Tester (AASHA Flagships + Compiled Builds vs Competitors).

Evaluates all compiled HTMLs (`FusedArena v2`, `Arena`, `Learning`) and flagship prototypes
against both the 12-flagship Drive rubric and 5 competitor profiles (Khan Academy, PhET,
Physics Wallah, DIKSHA/ePathshala, Visually-Rich YouTube).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aasha.benchmark.html_benchmark_rubric import (
    COMPETITOR_BENCHMARK_PROFILES,
    compare_html_against_rubric,
    evaluate_deep_competitor_dimensions,
    load_rubric,
)


def run_bulk_deep_quality_test(
    target_dirs: list[Path],
    output_json: Path | None = None,
) -> dict[str, Any]:
    rubric = load_rubric()
    html_files: list[Path] = []
    seen: set[Path] = set()
    for d in target_dirs:
        if not d.exists():
            continue
        candidates = [d] if d.is_file() else sorted(d.rglob("*.html"))
        for p in candidates:
            rp = p.resolve()
            if rp not in seen and p.is_file():
                seen.add(rp)
                html_files.append(p)

    rows: list[dict[str, Any]] = []
    defect_histogram: dict[str, int] = {}
    for p in html_files:
        rub_res = compare_html_against_rubric(p, rubric)
        deep_res = evaluate_deep_competitor_dimensions(p)
        for df in deep_res["defects"]:
            key = df.split(":")[0]
            defect_histogram[key] = defect_histogram.get(key, 0) + 1
        rows.append({
            "filename": p.name,
            "path": str(p),
            "size_bytes": deep_res["size_bytes"],
            "rubric_score": rub_res["score"],
            "rubric_verdict": rub_res["verdict"],
            "hard_gate_pass": rub_res["hard_gate_pass"],
            "deep_composite_score": deep_res["deep_composite_score"],
            "beats_all_competitors": deep_res["beats_all_competitors"],
            "dimension_scores": deep_res["dimension_scores"],
            "features": deep_res["features"],
            "defects": deep_res["defects"],
        })

    total = len(rows)
    hard_pass = sum(1 for r in rows if r["hard_gate_pass"])
    beats_all = sum(1 for r in rows if r["beats_all_competitors"])
    avg_rubric = round(sum(r["rubric_score"] for r in rows) / total, 2) if total else 0.0
    avg_deep = round(sum(r["deep_composite_score"] for r in rows) / total, 2) if total else 0.0

    report = {
        "schema_version": "aasha.bulk_deep_quality_report.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "files_tested": total,
        "hard_gate_pass_count": hard_pass,
        "beats_all_competitors_count": beats_all,
        "average_rubric_score": avg_rubric,
        "average_deep_composite_score": avg_deep,
        "competitor_baselines": {
            k: v["composite"] for k, v in COMPETITOR_BENCHMARK_PROFILES.items()
        },
        "defect_histogram": dict(sorted(defect_histogram.items(), key=lambda x: -x[1])),
        "results": rows,
    }
    if output_json:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="AASHA Bulk Deep HTML Quality & Competitor Comparison Tester")
    parser.add_argument("dirs", nargs="+", help="Directories or HTML files to evaluate")
    parser.add_argument("--output-json", help="Path to save JSON report")
    args = parser.parse_args()
    out_p = Path(args.output_json) if args.output_json else None
    rep = run_bulk_deep_quality_test([Path(d) for d in args.dirs], out_p)
    print(json.dumps({
        k: rep[k] for k in (
            "files_tested", "hard_gate_pass_count", "beats_all_competitors_count",
            "average_rubric_score", "average_deep_composite_score",
            "competitor_baselines", "defect_histogram",
        )
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
