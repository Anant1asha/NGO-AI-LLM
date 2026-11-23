"""
G98: Offline Student Peer Tournament QR Bracket Sync & Badge Mint
Syncs a signed offline classroom tournament bracket receipt to a student's
local portfolio, mints a deterministic Seva/Arena podium badge, and verifies
SHA-256 receipt integrity with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _sign_badge(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "badge_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def sync_offline_tournament_qr_and_mint_badge(
    student_id: str,
    tournament_id: str,
    chapter_id: str,
    rank_position: int,
    score_pct: float,
) -> Dict[str, Any]:
    sid = str(student_id or "").strip()
    tid = str(tournament_id or "").strip()
    chid = str(chapter_id or "").strip()
    if not sid or not tid or not chid:
        return {"ok": False, "error": "STUDENT_TOURNAMENT_AND_CHAPTER_REQUIRED"}

    rank = int(rank_position)
    if rank < 1:
        return {"ok": False, "error": "RANK_MUST_BE_POSITIVE"}

    score = float(score_pct)
    if score < 0 or score > 100:
        return {"ok": False, "error": "SCORE_OUT_OF_BOUNDS"}

    if rank == 1:
        badge_tier = "GOLD_SEVA_CHAMPION"
        xp_awarded = 60
    elif rank == 2:
        badge_tier = "SILVER_ARENA_FINALIST"
        xp_awarded = 40
    elif rank == 3:
        badge_tier = "BRONZE_PODIUM_SCHOLAR"
        xp_awarded = 25
    else:
        badge_tier = "PARTICIPATION_ARENA_SCHOLAR"
        xp_awarded = 15

    badge_id = f"BADGE-{tid.upper()}-{sid.upper()}"
    receipt: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.student.tournament.badge.v1",
        "badge_id": badge_id,
        "student_id": sid,
        "tournament_id": tid,
        "chapter_id": chid,
        "rank_position": rank,
        "score_pct": round(score, 1),
        "badge_tier": badge_tier,
        "xp_awarded": xp_awarded,
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["badge_sha256"] = _sign_badge(receipt)
    return receipt


def verify_minted_badge_receipt(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("badge_sha256"):
        return False
    return _sign_badge(receipt) == receipt["badge_sha256"]
