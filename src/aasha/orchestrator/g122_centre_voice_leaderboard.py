"""
G122: Offline Centre Voice Elo Leaderboard Export
Aggregates peer voice challenge Elo ratings into a ranked offline centre
leaderboard and bilingual celebration export with SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _seal_leaderboard(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "leaderboard_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_centre_voice_elo_leaderboard(
    center_id: str,
    week_id: str,
    player_elos: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    wid = str(week_id or "").strip().upper()
    if not cid or not wid:
        return {"ok": False, "error": "CENTER_AND_WEEK_REQUIRED"}
    if not player_elos:
        return {"ok": False, "error": "PLAYER_ELOS_REQUIRED"}

    cleaned: List[Dict[str, Any]] = []
    for row in player_elos:
        sid = str(row.get("student_id") or "").strip().upper()
        elo = int(row.get("elo", 0))
        if not sid or elo < 400 or elo > 3000:
            return {"ok": False, "error": "INVALID_PLAYER_ELO_ROW"}
        cleaned.append({"student_id": sid, "elo": elo})

    ranked = sorted(cleaned, key=lambda r: (-r["elo"], r["student_id"]))
    for idx, entry in enumerate(ranked, start=1):
        entry["rank"] = idx

    top = ranked[0]
    leaderboard_id = f"VELB-{cid}-{wid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.centre.voice.leaderboard.v1",
        "leaderboard_id": leaderboard_id,
        "center_id": cid,
        "week_id": wid,
        "player_count": len(ranked),
        "top_student_id": top["student_id"],
        "top_elo": top["elo"],
        "rankings": ranked,
        "celebration_hi": f"{cid} सप्ताह {wid} स्वर लीडरबोर्ड शीर्ष: {top['student_id']} (Elo {top['elo']})",
        "celebration_en": f"{cid} Week {wid} Voice Elo Leader: {top['student_id']} (Elo {top['elo']})",
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["leaderboard_sha256"] = _seal_leaderboard(result)
    return result


def verify_centre_voice_leaderboard(lb: Dict[str, Any]) -> bool:
    if not lb.get("ok") or not lb.get("leaderboard_sha256"):
        return False
    return _seal_leaderboard(lb) == lb["leaderboard_sha256"]
