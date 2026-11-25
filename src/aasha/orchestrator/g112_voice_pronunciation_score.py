"""
G112: Offline Voice Phoneme Student Attempt & Pronunciation Score
Evaluates a student's offline spoken/phoneme attempt against expected tokens,
computes pronunciation accuracy %, identifies missed tokens, awards XP, and
signs a SHA-256 receipt with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _sign_attempt(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "attempt_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def score_student_voice_phoneme_attempt(
    student_id: str,
    quiz_id: str,
    expected_tokens: List[str],
    spoken_tokens: List[str],
) -> Dict[str, Any]:
    sid = str(student_id or "").strip()
    qid = str(quiz_id or "").strip()
    exp = [str(t or "").strip().lower() for t in (expected_tokens or []) if str(t or "").strip()]
    spk = [str(t or "").strip().lower() for t in (spoken_tokens or []) if str(t or "").strip()]
    if not sid or not qid or not exp:
        return {"ok": False, "error": "STUDENT_QUIZ_AND_EXPECTED_TOKENS_REQUIRED"}

    spk_set = set(spk)
    matched = [t for t in exp if t in spk_set]
    missed = [t for t in exp if t not in spk_set]
    score_pct = round((len(matched) / len(exp)) * 100.0, 1)
    mastery_cleared = score_pct >= 75.0
    xp_earned = 30 if mastery_cleared else 10

    attempt_id = f"VATT-{sid.upper()}-{qid.upper()}"
    receipt: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.voice.phoneme.attempt.v1",
        "attempt_id": attempt_id,
        "student_id": sid,
        "quiz_id": qid,
        "expected_count": len(exp),
        "matched_count": len(matched),
        "missed_tokens": missed,
        "pronunciation_score_pct": score_pct,
        "mastery_cleared": mastery_cleared,
        "xp_earned": xp_earned,
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["attempt_sha256"] = _sign_attempt(receipt)
    return receipt


def verify_voice_attempt_receipt(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("attempt_sha256"):
        return False
    return _sign_attempt(receipt) == receipt["attempt_sha256"]
