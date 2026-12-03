"""
Cloud Colab-to-GitHub Autonomous Loop Runner (aasha_colab_v2_runner.py)
Workflow:
  1. Read PC_ANTIGRAVITY_STATE.json with retry logic (`atomic_state_store.py`).
  2. Run `design_agent.py` to map chapter concepts & bilingual Q&A to Tier 1/2/3.
  3. Pack into a self-contained HTML5 file via `learn_arena_assembler.py`.
  4. Run `node scripts/verify-gate.mjs <output.html>`. On size/URL failure, trigger
     automatic asset downsampling (`high` -> `medium` -> `low`) and re-verify.
  5. Copy verified bundle into `HITL_REVIEW_QUEUE/` and atomically update `PC_ANTIGRAVITY_STATE.json`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict

from aasha.orchestrator.atomic_state_store import atomic_write_state, read_state_with_retry
from aasha.orchestrator.design_agent import build_chapter_design_spec
from aasha.orchestrator.learn_arena_assembler import assemble_learn_arena_html


def run_colab_v2_cycle(
    repo_root: Path | str,
    state_path: Path | str,
    chapter_id: str,
    subject: str,
    grade: int,
    topic: str,
    extra_binary_assets: Dict[str, bytes] | None = None,
) -> Dict[str, Any]:
    root = Path(repo_root).resolve()
    state_file = Path(state_path).resolve()
    state = read_state_with_retry(state_file)

    design_spec = build_chapter_design_spec(
        chapter_id=chapter_id,
        subject=subject,
        grade=grade,
        topic=topic,
    )

    out_dir = root / "output" / "colab_v2_builds"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_html = out_dir / f"{chapter_id}_Arena.html"

    verify_gate = root / "scripts" / "verify-gate.mjs"
    gate_report: Dict[str, Any] = {}
    selected_quality = "high"

    for quality in ("high", "medium", "low"):
        selected_quality = quality
        assemble_learn_arena_html(
            design_spec=design_spec,
            output_path=out_html,
            asset_quality=quality,
            extra_binary_assets=extra_binary_assets if quality == "high" else None,
        )
        proc = subprocess.run(
            ["node", str(verify_gate), str(out_html)],
            cwd=str(root),
            capture_output=True,
            text=True,
        )
        if proc.stdout.strip():
            gate_report = json.loads(proc.stdout)
        if proc.returncode == 0 and gate_report.get("ok"):
            break

    if not gate_report.get("ok"):
        return {
            "ok": False,
            "error": "VERIFY_GATE_FAILED_AFTER_DOWNSAMPLING",
            "gate_report": gate_report,
        }

    hitl_dir = root / "HITL_REVIEW_QUEUE"
    hitl_dir.mkdir(parents=True, exist_ok=True)
    hitl_bundle = hitl_dir / out_html.name
    shutil.copy2(out_html, hitl_bundle)

    state["last_verified_chapter_id"] = chapter_id
    state["last_verified_tier"] = design_spec["tier"]
    state["last_verified_quality"] = selected_quality
    state["last_hitl_queue_bundle"] = str(hitl_bundle.relative_to(root))
    atomic_write_state(state_file, state)

    return {
        "ok": True,
        "chapter_id": chapter_id,
        "tier": design_spec["tier"],
        "engine": design_spec["engine"],
        "quality": selected_quality,
        "output_html": str(out_html),
        "hitl_bundle": str(hitl_bundle),
        "gate_report": gate_report,
    }
