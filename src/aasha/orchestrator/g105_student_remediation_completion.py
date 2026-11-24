"""
G105: Offline Student Remediation Exercise Completion Sync
Records a student's offline remediation exercise attempt and post-score,
evaluates mastery clearance (>= 75%), awards XP, and signs a SHA-256
receipt with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _sign_completion(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "completion_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def record_student_remediation_completion(
    student_id: str,
    export_id: str,
    node_id: str,
    post_score_pct: float,
    attempts: int = 1,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip()
    eid = str(export_id or "").strip()
    nid = str(node_id or "").strip()
    if not sid or not eid or not nid:
        return {"ok": False, "error": "STUDENT_EXPORT_AND_NODE_REQUIRED"}

    score = float(post_score_pct)
    att = int(attempts)
    if score < 0 or score > 100 or att < 1:
        return {"ok": False, "error": "INVALID_SCORE_OR_ATTEMPTS"}

    mastery_cleared = score >= 75.0
    xp_earned = 35 if mastery_cleared else 15
    completion_id = f"REMC-{sid.upper()}-{nid.upper()}"
    receipt: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.student.remediation.completion.v1",
        "completion_id": completion_id,
        "student_id": sid,
        "export_id": eid,
        "node_id": nid,
        "post_score_pct": round(score, 1),
        "attempts": att,
        "mastery_cleared": mastery_cleared,
        "xp_earned": xp_earned,
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["completion_sha256"] = _sign_completion(receipt)
    return receipt


def verify_remediation_completion(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("completion_sha256"):
        return False
    return _sign_completion(receipt) == receipt["completion_sha256"]
