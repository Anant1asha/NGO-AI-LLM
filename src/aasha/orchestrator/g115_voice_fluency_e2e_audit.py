"""
G115: Offline Voice Fluency Ecosystem End-to-End Pipeline & Cross-Table Audit
Chains G111 (Voice Phoneme Remediation Quiz) -> G112 (Pronunciation Attempt)
-> G113 (Teacher Voice Fluency Report) -> G114 (Parent Voice Progress Card)
and seals the full offline voice fluency pipeline with SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional

from src.aasha.orchestrator.g111_voice_phoneme_remediation_quiz import (
    build_voice_phoneme_remediation_quiz,
)
from src.aasha.orchestrator.g112_voice_pronunciation_score import (
    score_student_voice_phoneme_attempt,
)
from src.aasha.orchestrator.g113_teacher_voice_fluency_report import (
    build_teacher_voice_fluency_report,
)
from src.aasha.orchestrator.g114_parent_voice_progress_card import (
    build_parent_voice_progress_audio_card,
)


def _seal_e2e(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "voice_e2e_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def run_voice_fluency_e2e_audit(
    center_id: str,
    student_id: str,
    target_node_id: str = "G6_CH07_N4_LIKE_UNLIKE_ADD",
    spoken_phonemes: Optional[List[str]] = None,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip()
    sid = str(student_id or "").strip()
    nid = str(target_node_id or "").strip()
    if not cid or not sid or not nid:
        return {"ok": False, "error": "CENTER_STUDENT_AND_NODE_REQUIRED"}

    quiz = build_voice_phoneme_remediation_quiz(
        chapter_id="CH07",
        node_id=nid,
        prompt_hi="bhinn ansh har",
        prompt_en="fraction numerator denominator",
    )
    if not quiz.get("ok"):
        return {"ok": False, "error": quiz.get("error", "G111_QUIZ_FAILED")}

    attempt = score_student_voice_phoneme_attempt(
        student_id=sid,
        quiz_id=quiz["quiz_id"],
        expected_tokens=["bhinn", "ansh", "har"],
        spoken_tokens=spoken_phonemes or ["bhinn", "ansh", "har"],
    )
    if not attempt.get("ok"):
        return {"ok": False, "error": attempt.get("error", "G112_ATTEMPT_FAILED")}

    report = build_teacher_voice_fluency_report(
        center_id=cid,
        quiz_id=quiz["quiz_id"],
        attempts=[attempt],
    )
    if not report.get("ok"):
        return {"ok": False, "error": report.get("error", "G113_REPORT_FAILED")}

    avg_score = report["avg_pronunciation_score_pct"]
    card = build_parent_voice_progress_audio_card(
        student_id=sid,
        center_id=cid,
        quiz_id=quiz["quiz_id"],
        avg_score_pct=avg_score,
        fluency_tier=report["fluency_tier"],
    )
    if not card.get("ok"):
        return {"ok": False, "error": card.get("error", "G114_CARD_FAILED")}

    audit_id = f"VE2E-{cid.upper()}-{sid.upper()}-{quiz['quiz_id'].upper()}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.voice.e2e.audit.v1",
        "audit_id": audit_id,
        "center_id": cid,
        "student_id": sid,
        "target_node_id": nid,
        "quiz_id": quiz["quiz_id"],
        "attempt_id": attempt["attempt_id"],
        "report_id": report["report_id"],
        "card_id": card["card_id"],
        "avg_score_pct": avg_score,
        "fluency_tier": report["fluency_tier"],
        "stages_verified": ["G111", "G112", "G113", "G114"],
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["voice_e2e_sha256"] = _seal_e2e(result)
    return result


def verify_voice_fluency_e2e_audit(audit: Dict[str, Any]) -> bool:
    if not audit.get("ok") or not audit.get("voice_e2e_sha256"):
        return False
    return _seal_e2e(audit) == audit["voice_e2e_sha256"]
