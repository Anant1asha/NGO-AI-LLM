from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any


def normalize_answer(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).casefold().strip()
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def score_predictions(predictions_path: Path) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    total = 0
    with predictions_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            required = ("model_id", "record_id", "expected_answer", "predicted_answer")
            missing = [key for key in required if key not in row]
            if missing:
                raise ValueError(f"Line {line_number} missing fields: {', '.join(missing)}")
            expected = normalize_answer(row["expected_answer"])
            predicted = normalize_answer(row["predicted_answer"])
            item = {
                "correct": bool(expected) and expected == predicted,
                "answered": bool(predicted),
                "parse_valid": bool(row.get("parse_valid", True)),
                "subject": str(row.get("subject", "unknown")),
                "task_type": str(row.get("task_type", "unknown")),
            }
            grouped[str(row["model_id"])].append(item)
            total += 1

    results: dict[str, Any] = {}
    for model_id, rows in sorted(grouped.items()):
        count = len(rows)
        results[model_id] = {
            "examples": count,
            "answered": sum(row["answered"] for row in rows),
            "exact_match": sum(row["correct"] for row in rows) / count if count else 0.0,
            "answer_rate": sum(row["answered"] for row in rows) / count if count else 0.0,
            "parse_valid_rate": sum(row["parse_valid"] for row in rows) / count if count else 0.0,
            "by_subject": _breakdown(rows, "subject"),
            "by_task_type": _breakdown(rows, "task_type"),
        }
    return {
        "schema_version": "1.0.0",
        "prediction_rows": total,
        "models": results,
        "metric_note": "Exact match is a strict normalized string metric. It is not a substitute for rubric-based reasoning, mathematical equivalence, teacher review, or multimodal grounding evaluation."
    }


def _breakdown(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[row[key]].append(row)
    return {
        name: {
            "examples": len(items),
            "exact_match": sum(item["correct"] for item in items) / len(items),
            "answer_rate": sum(item["answered"] for item in items) / len(items),
        }
        for name, items in sorted(buckets.items())
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score AASHA model prediction JSONL")
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result = score_predictions(args.predictions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
