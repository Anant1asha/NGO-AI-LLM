"""
G104: Offline Teacher Remediation Lesson Export from Dispatch
Converts a district solar/pedagogy dispatch ticket and misconception hotspot
nodes into a bilingual (Hindi + English) offline printable remediation lesson
pack with SHA-256 verification and zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _sign_export(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "export_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def export_remediation_lesson_pack_from_dispatch(
    dispatch_id: str,
    center_id: str,
    chapter_id: str,
    hotspot_nodes: List[str],
    bilingual_mode: str = "HI_EN",
) -> Dict[str, Any]:
    did = str(dispatch_id or "").strip()
    cid = str(center_id or "").strip()
    chid = str(chapter_id or "").strip()
    nodes = [str(n or "").strip() for n in (hotspot_nodes or []) if str(n or "").strip()]
    if not did or not cid or not chid:
        return {"ok": False, "error": "DISPATCH_CENTER_AND_CHAPTER_REQUIRED"}
    if not nodes:
        return {"ok": False, "error": "HOTSPOT_NODES_REQUIRED"}

    exercises = [
        {
            "node_id": node,
            "prompt_en": f"Guide learners through step-by-step concept check for {node}.",
            "prompt_hi": f"{node} के लिए चरण-दर-चरण अवधारणा अभ्यास कराएं।",
            "zero_spoiler_hint": True,
        }
        for node in nodes
    ]

    export_id = f"REM-{cid.upper()}-{chid.upper()}"
    pack: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.remediation.lesson.export.v1",
        "export_id": export_id,
        "dispatch_id": did,
        "center_id": cid,
        "chapter_id": chid,
        "bilingual_mode": str(bilingual_mode or "HI_EN").strip(),
        "hotspot_nodes": nodes,
        "exercises": exercises,
        "offline_only": True,
        "zero_external_urls": True,
    }
    pack["export_sha256"] = _sign_export(pack)
    return pack


def verify_remediation_lesson_pack(pack: Dict[str, Any]) -> bool:
    if not pack.get("ok") or not pack.get("export_sha256"):
        return False
    return _sign_export(pack) == pack["export_sha256"]
