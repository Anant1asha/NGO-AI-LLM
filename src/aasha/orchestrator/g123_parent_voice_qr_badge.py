"""
G123: Offline Parent Voice Celebration QR Badge
Issues cryptographic bilingual QR celebration badges for top centre voice
Elo performers with offline SHA-256 tamper verification (0 external URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_badge(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k not in ("badge_sha256", "qr_payload")}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def issue_parent_voice_qr_badge(
    student_id: str,
    center_id: str,
    week_id: str,
    elo_score: int,
    rank: int = 1,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    wid = str(week_id or "").strip().upper()
    elo = int(elo_score)
    rk = int(rank)
    if not sid or not cid or not wid or elo < 400 or elo > 3000 or rk <= 0:
        return {"ok": False, "error": "INVALID_VOICE_QR_BADGE_INPUT"}

    badge_id = f"VQR-{cid}-{wid}-{sid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.parent.voice.qr.v1",
        "badge_id": badge_id,
        "student_id": sid,
        "center_id": cid,
        "week_id": wid,
        "elo_score": elo,
        "rank": rk,
        "message_hi": f"बधाई हो! {sid} ने {cid} में रैंक #{rk} (Elo {elo}) प्राप्त किया।",
        "message_en": f"Congratulations! {sid} achieved Rank #{rk} (Elo {elo}) at {cid}.",
        "offline_only": True,
        "zero_external_urls": True,
    }
    sha = _seal_badge(result)
    result["badge_sha256"] = sha
    result["qr_payload"] = f"AASHA-VQR|{badge_id}|{sid}|{cid}|{elo}|{sha[:12]}"
    return result


def verify_parent_voice_qr_badge(badge: Dict[str, Any]) -> bool:
    if not badge.get("ok") or not badge.get("badge_sha256") or not badge.get("qr_payload"):
        return False
    expected = _seal_badge(badge)
    if expected != badge["badge_sha256"]:
        return False
    return str(badge["qr_payload"]).endswith(f"|{expected[:12]}")
