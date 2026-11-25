"""
G114: Offline Parent Voice Fluency Progress Audio Card
Generates bilingual (Hindi + English) offline parent voice fluency progress
cards with deterministic audio cue markers and SHA-256 verification (0 URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _sign_card(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "voice_card_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_parent_voice_progress_audio_card(
    student_id: str,
    center_id: str,
    quiz_id: str,
    avg_score_pct: float,
    fluency_tier: str = "FLUENCY_MASTERED",
) -> Dict[str, Any]:
    sid = str(student_id or "").strip()
    cid = str(center_id or "").strip()
    qid = str(quiz_id or "").strip()
    if not sid or not cid or not qid:
        return {"ok": False, "error": "STUDENT_CENTER_AND_QUIZ_REQUIRED"}

    score = float(avg_score_pct)
    if score < 0 or score > 100:
        return {"ok": False, "error": "SCORE_OUT_OF_BOUNDS"}

    card_id = f"PVC-{sid.upper()}-{qid.upper()}"
    card: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.parent.voice.card.v1",
        "card_id": card_id,
        "student_id": sid,
        "center_id": cid,
        "quiz_id": qid,
        "avg_score_pct": round(score, 1),
        "fluency_tier": str(fluency_tier or "FLUENCY_MASTERED").strip(),
        "audio_script_hi": f"आपके बच्चे ने {qid} उच्चारण अभ्यास में {round(score, 1)}% अंक प्राप्त किए।",
        "audio_script_en": f"Your child achieved {round(score, 1)}% in voice fluency {qid}.",
        "offline_only": True,
        "zero_external_urls": True,
    }
    card["voice_card_sha256"] = _sign_card(card)
    return card


def verify_parent_voice_progress_card(card: Dict[str, Any]) -> bool:
    if not card.get("ok") or not card.get("voice_card_sha256"):
        return False
    return _sign_card(card) == card["voice_card_sha256"]
