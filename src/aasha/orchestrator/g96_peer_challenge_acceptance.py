"""
G96: Offline Student Peer Challenge Acceptance & Score Merge
Accepts an offline LAN/QR peer Arena challenge invite, computes deterministic
head-to-head winner and XP/ELO deltas, and signs a SHA-256 merge receipt
with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def accept_and_merge_peer_challenge(
    invite_code: str,
    challenger_id: str,
    challenger_score_pct: float,
    responder_id: str,
    responder_score_pct: float,
    chapter_id: str,
    genre_id: str = "GENRE-CRICKET-STRATEGY-ARENA",
) -> Dict[str, Any]:
    inv = str(invite_code or "").strip()
    cid = str(challenger_id or "").strip()
    rid = str(responder_id or "").strip()
    chid = str(chapter_id or "").strip()
    if not inv or not cid or not rid or not chid:
        return {"ok": False, "error": "INVITE_CHALLENGER_RESPONDER_AND_CHAPTER_REQUIRED"}
    if cid == rid:
        return {"ok": False, "error": "SELF_CHALLENGE_NOT_ALLOWED"}

    c_score = max(0.0, min(100.0, round(float(challenger_score_pct), 1)))
    r_score = max(0.0, min(100.0, round(float(responder_score_pct), 1)))

    if r_score > c_score:
        winner_id = rid
        outcome = "RESPONDER_WIN"
        xp_challenger = 15
        xp_responder = 40
    elif c_score > r_score:
        winner_id = cid
        outcome = "CHALLENGER_WIN"
        xp_challenger = 40
        xp_responder = 15
    else:
        winner_id = "TIE"
        outcome = "TIE"
        xp_challenger = 25
        xp_responder = 25

    elo_delta = round(abs(r_score - c_score) * 0.4 + 8.0, 1)

    receipt: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.peer.arena.acceptance.v1",
        "invite_code": inv,
        "challenger_id": cid,
        "responder_id": rid,
        "chapter_id": chid,
        "genre_id": str(genre_id or "GENRE-CRICKET-STRATEGY-ARENA").strip(),
        "challenger_score_pct": c_score,
        "responder_score_pct": r_score,
        "winner_id": winner_id,
        "outcome": outcome,
        "xp_challenger": xp_challenger,
        "xp_responder": xp_responder,
        "elo_delta": elo_delta,
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["acceptance_sha256"] = hashlib.sha256(
        json.dumps(receipt, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return receipt
