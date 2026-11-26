"""
G121: Offline Student Peer Voice Challenge Pack
Resolves offline peer-to-peer pronunciation challenge battles with Elo rating
updates (K=32) and deterministic SHA-256 verification (0 external URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_battle(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "peer_voice_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def resolve_peer_voice_challenge(
    challenger_id: str,
    defender_id: str,
    quiz_id: str,
    challenger_score_pct: float,
    defender_score_pct: float,
    challenger_elo: int = 1200,
    defender_elo: int = 1200,
) -> Dict[str, Any]:
    cid = str(challenger_id or "").strip().upper()
    did = str(defender_id or "").strip().upper()
    qid = str(quiz_id or "").strip().upper()
    if not cid or not did or not qid or cid == did:
        return {"ok": False, "error": "DISTINCT_CHALLENGER_DEFENDER_AND_QUIZ_REQUIRED"}

    c_score = round(float(challenger_score_pct), 1)
    d_score = round(float(defender_score_pct), 1)
    if c_score < 0 or c_score > 100 or d_score < 0 or d_score > 100:
        return {"ok": False, "error": "SCORE_OUT_OF_BOUNDS"}

    expected_c = 1.0 / (1.0 + 10.0 ** ((defender_elo - challenger_elo) / 400.0))
    actual_c = 1.0 if c_score > d_score else (0.5 if c_score == d_score else 0.0)
    elo_delta = round(32.0 * (actual_c - expected_c))
    winner_id = cid if c_score > d_score else (did if d_score > c_score else "DRAW")

    challenge_id = f"PVB-{cid}-{did}-{qid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.peer.voice.battle.v1",
        "challenge_id": challenge_id,
        "challenger_id": cid,
        "defender_id": did,
        "quiz_id": qid,
        "challenger_score_pct": c_score,
        "defender_score_pct": d_score,
        "winner_id": winner_id,
        "challenger_elo_before": int(challenger_elo),
        "challenger_elo_after": int(challenger_elo) + elo_delta,
        "defender_elo_after": int(defender_elo) - elo_delta,
        "elo_delta": elo_delta,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["peer_voice_sha256"] = _seal_battle(result)
    return result


def verify_peer_voice_challenge(battle: Dict[str, Any]) -> bool:
    if not battle.get("ok") or not battle.get("peer_voice_sha256"):
        return False
    return _seal_battle(battle) == battle["peer_voice_sha256"]
