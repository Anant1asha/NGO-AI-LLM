"""
G111: Offline Voice Phoneme Remediation Sync & Quiz
Builds bilingual (Hindi/Vernacular + English) offline voice read-aloud phoneme
cues paired with a zero-spoiler remediation micro-quiz and SHA-256 integrity
verification (0 external URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _sign_voice_quiz(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "voice_quiz_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_voice_phoneme_remediation_quiz(
    chapter_id: str,
    node_id: str,
    prompt_hi: str,
    prompt_en: str = "",
    language: str = "hi",
) -> Dict[str, Any]:
    chid = str(chapter_id or "").strip()
    nid = str(node_id or "").strip()
    phi = str(prompt_hi or "").strip()
    if not chid or not nid or not phi:
        return {"ok": False, "error": "CHAPTER_NODE_AND_PROMPT_REQUIRED"}

    tokens = [t for t in phi.split() if t]
    phoneme_cues: List[Dict[str, Any]] = []
    t_ms = 0
    for idx, tok in enumerate(tokens):
        dur = max(180, len(tok) * 65)
        phoneme_cues.append({
            "index": idx,
            "token": tok,
            "start_ms": t_ms,
            "end_ms": t_ms + dur,
        })
        t_ms += dur + 40

    quiz_id = f"VQZ-{chid.upper()}-{nid.upper()}"
    pack: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.voice.phoneme.remediation.v1",
        "quiz_id": quiz_id,
        "chapter_id": chid,
        "node_id": nid,
        "language": str(language or "hi").strip(),
        "prompt_hi": phi,
        "prompt_en": str(prompt_en or "").strip(),
        "phoneme_cues": phoneme_cues,
        "cue_count": len(phoneme_cues),
        "zero_spoiler_hints": [
            "अवधारणा के मुख्य शब्द को ध्यान से सुनें / Listen for the core concept keyword.",
            "पहले उदाहरण की तुलना करें / Compare with the first worked example.",
            "अंतिम चरण की पुनः जांच करें / Re-verify the final step.",
        ],
        "offline_only": True,
        "zero_external_urls": True,
    }
    pack["voice_quiz_sha256"] = _sign_voice_quiz(pack)
    return pack


def verify_voice_phoneme_remediation_quiz(pack: Dict[str, Any]) -> bool:
    if not pack.get("ok") or not pack.get("voice_quiz_sha256"):
        return False
    return _sign_voice_quiz(pack) == pack["voice_quiz_sha256"]
