"""
Automated NCERT Chapter Ingestion & Gate-Verified Compiler Pipeline
Converts structured NCERT/NEP 2020 chapter payloads (scraped PDF text,
learning outcomes, worked examples, and Q&A items) into canonical
NCERT_CHAPTER_BANK + CHAPTER_QA_BANK entries, compiles them through
learn_arena_assembler.py, and verifies them with scripts/verify-gate.mjs.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from aasha.orchestrator.design_agent import build_chapter_design_spec
from aasha.orchestrator.k12_curriculum_matrix import CHAPTER_QA_BANK
from aasha.orchestrator.learn_arena_assembler import assemble_learn_arena_html
from aasha.orchestrator.ncert_curriculum_scraper_bank import NCERT_CHAPTER_BANK


def ingest_and_compile_ncert_chapter(
    payload: Dict[str, Any],
    repo_root: Path,
    asset_quality: str = "high",
) -> Dict[str, Any]:
    chapter_id = str(payload["chapter_id"]).strip().upper()
    subject = str(payload["subject"]).strip().lower()
    grade = int(payload["grade"])
    topic = str(payload["topic"]).strip()

    # Validate & normalize 4-tier H1->H4 hints and zero-spoiler misconceptions
    qa_list: List[Dict[str, Any]] = []
    for idx, q in enumerate(payload.get("bilingual_qa", [])):
        hints_en = list(q.get("hints_en") or [])
        hints_hi = list(q.get("hints_hi") or [])
        while len(hints_en) < 4:
            hints_en.append(f"H{len(hints_en) + 1}: Re-read the {topic} concept card and test in the lab.")
        while len(hints_hi) < 4:
            hints_hi.append(f"H{len(hints_hi) + 1}: {topic} के सिद्धांत कार्ड को पढ़ें और लैब में जाँचें।")
        c_idx = int(q.get("correct_index", 0))
        opts_en = list(q.get("options_en") or ["Verified concept", "Incorrect assumption", "Unrelated claim"])
        m_en = list(q.get("m_en") or ["" for _ in opts_en])
        m_hi = list(q.get("m_hi") or ["" for _ in opts_en])
        if 0 <= c_idx < len(m_en):
            m_en[c_idx] = ""
        if 0 <= c_idx < len(m_hi):
            m_hi[c_idx] = ""
        qa_list.append(
            {
                "id": str(q.get("id") or f"Q{idx + 1}-{chapter_id}"),
                "en": str(q["en"]),
                "hi": str(q["hi"]),
                "options_en": opts_en,
                "options_hi": list(q.get("options_hi") or opts_en),
                "correct_index": c_idx,
                "hints_en": hints_en[:4],
                "hints_hi": hints_hi[:4],
                "m_en": m_en,
                "m_hi": m_hi,
            }
        )

    chapter_material = {
        "chapter_ref": str(payload.get("chapter_ref") or f"NCERT Class {grade} {subject.title()} • NEP 2020"),
        "learning_outcomes": list(payload.get("learning_outcomes") or [f"NCF-SE: Masters {topic} (Class {grade})."]),
        "inquiry_hook_en": str(payload.get("inquiry_hook_en") or f"How does {topic} apply in daily life?"),
        "inquiry_hook_hi": str(payload.get("inquiry_hook_hi") or f"दैनिक जीवन में {topic} कैसे उपयोगी है?"),
        "concepts": list(payload.get("concepts") or []),
        "iks_note": str(payload.get("iks_note") or f"Indian knowledge traditions connected to {topic}."),
        "worked_examples": list(payload.get("worked_examples") or []),
        "glossary": list(payload.get("glossary") or []),
        "svg_diagram": str(
            payload.get("svg_diagram")
            or '<svg viewBox="0 0 320 90" width="100%" height="90"><rect x="20" y="15" width="280" height="60" rx="10" fill="#1e293b" stroke="#38bdf8"/><text x="45" y="50" fill="#38bdf8" font-size="13">NCERT Concept Diagram</text></svg>'
        ),
    }

    NCERT_CHAPTER_BANK[chapter_id] = chapter_material
    if qa_list:
        CHAPTER_QA_BANK[chapter_id] = qa_list

    spec = build_chapter_design_spec(
        chapter_id=chapter_id,
        subject=subject,
        grade=grade,
        topic=topic,
        bilingual_qa=qa_list or None,
    )
    out_html = repo_root / "HITL_REVIEW_QUEUE" / f"{chapter_id}_Arena.html"
    build_res = assemble_learn_arena_html(spec, out_html, asset_quality=asset_quality)
    gate_proc = subprocess.run(
        ["node", str(repo_root / "scripts" / "verify-gate.mjs"), str(out_html)],
        capture_output=True,
        text=True,
        check=False,
    )
    gate_report = json.loads(gate_proc.stdout) if gate_proc.stdout.strip() else {"ok": False}
    return {
        "ok": gate_proc.returncode == 0 and bool(gate_report.get("ok")),
        "chapter_id": chapter_id,
        "bytes": build_res["bytes"],
        "output_path": str(out_html),
        "gate_report": gate_report,
    }
