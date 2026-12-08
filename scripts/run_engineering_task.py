#!/usr/bin/env python3
"""Execute an explicit engineering task JSON; print evidence only to stdout."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.aasha.orchestrator.task_driven_engineering_loop import TaskDrivenEngineeringLoop, task_from_json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", help="Path to a JSON task spec")
    parser.add_argument("--root", default=str(ROOT), help="Repository root (defaults to project root)")
    args = parser.parse_args()
    try:
        task = task_from_json(args.task)
        result = TaskDrivenEngineeringLoop(args.root).execute(task)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"state": "BLOCKED", "errors": [str(exc)]}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["state"] == "COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
