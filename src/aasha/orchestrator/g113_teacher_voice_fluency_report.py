"""
G113: Offline Teacher Voice Phoneme Cohort Fluency Report
Aggregates student voice phoneme pronunciation attempts (G112) into a
cohort-level fluency report with clearance rate, tiering, and SHA-256
verification (0 external URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _sign_report(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "fluency_report_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_teacher_voice_fluency_report(
    center_id: str,
    quiz_id: str,
    attempts: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip()
    qid = str(quiz_id or "").strip()
    if not cid or not qid:
        return {"ok": False, "error": "CENTER_AND_QUIZ_REQUIRED"}
    if not attempts:
        return {"ok": False, "error": "ATTEMPTS_REQUIRED"}

    scores = [float(a.get("pronunciation_score_pct", 0.0)) for a in attempts]
    cleared = sum(1 for a in attempts if bool(a.get("mastery_cleared")))
    avg_score = round(sum(scores) / len(scores), 1)
    clearance_rate = round((cleared / len(attempts)) * 100.0, 1)
    fluency_tier = "FLUENCY_MASTERED" if avg_score >= 80.0 else "PRACTICE_RECOMMENDED"

    report_id = f"VFLU-{cid.upper()}-{qid.upper()}"
    report: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.teacher.voice.fluency.v1",
        "report_id": report_id,
        "center_id": cid,
        "quiz_id": qid,
        "attempt_count": len(attempts),
        "avg_pronunciation_score_pct": avg_score,
        "fluency_clearance_rate_pct": clearance_rate,
        "fluency_tier": fluency_tier,
        "offline_only": True,
        "zero_external_urls": True,
    }
    report["fluency_report_sha256"] = _sign_report(report)
    return report


def verify_teacher_voice_fluency_report(report: Dict[str, Any]) -> bool:
    if not report.get("ok") or not report.get("fluency_report_sha256"):
        return False
    return _sign_report(report) == report["fluency_report_sha256"]
