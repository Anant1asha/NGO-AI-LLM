"""
G141: Adaptive .og Remediation Worksheet & Micro-Quiz Dispatcher
Generates targeted offline bilingual (Hindi + English) remediation worksheets
from G140 Hachi ObjectGraph mastery traces with SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _seal_worksheet(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "worksheet_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_og_remediation_worksheet(
    student_id: str,
    graph_id: str,
    next_node: str,
    mastery_pct: float,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    gid = str(graph_id or "").strip().upper()
    node = str(next_node or "").strip()
    pct = round(float(mastery_pct), 2)

    if not sid or not gid or not node or pct < 0 or pct > 100:
        return {"ok": False, "error": "INVALID_OG_WORKSHEET_INPUT"}

    worksheet_id = f"OGWS-{gid}-{sid}-{node}"
    prompt_hi = f"अभ्यास पत्रक ({node}): {sid} के लिए {gid} में {pct}% दक्षता के बाद अगला कदम पूरा करें।"
    prompt_en = f"Remediation Worksheet ({node}): Next guided practice step for {sid} in {gid} (current mastery {pct}%)."
    items: List[Dict[str, str]] = [
        {"step": "1", "type": "CONCEPT_RECALL", "target_node": node},
        {"step": "2", "type": "GUIDED_EXAMPLE", "target_node": node},
        {"step": "3", "type": "MASTERY_CHECK", "target_node": node},
    ]

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.og.remediation.worksheet.v1",
        "worksheet_id": worksheet_id,
        "student_id": sid,
        "graph_id": gid,
        "target_node": node,
        "mastery_pct": pct,
        "prompt_hi": prompt_hi,
        "prompt_en": prompt_en,
        "items": items,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["worksheet_sha256"] = _seal_worksheet(result)
    return result


def verify_og_remediation_worksheet(ws: Dict[str, Any]) -> bool:
    if not ws.get("ok") or not ws.get("worksheet_sha256"):
        return False
    return _seal_worksheet(ws) == ws["worksheet_sha256"]
