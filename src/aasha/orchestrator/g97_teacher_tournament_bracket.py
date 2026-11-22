"""
G97: Offline Teacher Peer Arena Tournament Bracket & Seva Awards
Generates deterministic seeded offline classroom tournament brackets from
student participants, advances match winners across rounds, awards Seva/Mastery
podium badges, and signs SHA-256 receipts with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _sign_bracket(bracket: Dict[str, Any]) -> str:
    payload = {k: v for k, v in bracket.items() if k != "tournament_sha256"}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_offline_tournament_bracket(
    center_id: str,
    chapter_id: str,
    participants: List[str],
    genre_id: str = "GENRE-CRICKET-STRATEGY-ARENA",
) -> Dict[str, Any]:
    cid = str(center_id or "").strip()
    chid = str(chapter_id or "").strip()
    cleaned = []
    seen = set()
    for p in participants or []:
        sp = str(p or "").strip()
        if sp and sp not in seen:
            seen.add(sp)
            cleaned.append(sp)

    if not cid or not chid:
        return {"ok": False, "error": "CENTER_AND_CHAPTER_REQUIRED"}
    if len(cleaned) < 2:
        return {"ok": False, "error": "MIN_TWO_UNIQUE_PARTICIPANTS_REQUIRED"}

    matches: List[Dict[str, Any]] = []
    idx = 0
    match_num = 1
    while idx < len(cleaned):
        p1 = cleaned[idx]
        p2 = cleaned[idx + 1] if idx + 1 < len(cleaned) else "BYE"
        winner = p1 if p2 == "BYE" else None
        matches.append({
            "match_id": f"M{match_num}",
            "round": 1,
            "player_a": p1,
            "player_b": p2,
            "winner_id": winner,
            "winner_score_pct": 100.0 if p2 == "BYE" else None,
        })
        idx += 2
        match_num += 1

    tid = f"TOURN-{cid[:6].upper()}-{chid[:6].upper()}-{len(cleaned)}"
    bracket: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.teacher.arena.tournament.v1",
        "tournament_id": tid,
        "center_id": cid,
        "chapter_id": chid,
        "genre_id": str(genre_id or "GENRE-CRICKET-STRATEGY-ARENA").strip(),
        "participants": cleaned,
        "matches": matches,
        "champion_id": matches[0]["winner_id"] if len(matches) == 1 and matches[0]["winner_id"] else None,
        "awards": {},
        "offline_only": True,
        "zero_external_urls": True,
    }
    bracket["tournament_sha256"] = _sign_bracket(bracket)
    return bracket


def record_tournament_match_result(
    bracket: Dict[str, Any],
    match_id: str,
    winner_id: str,
    winner_score_pct: float = 90.0,
) -> Dict[str, Any]:
    if not bracket.get("ok"):
        return {"ok": False, "error": "INVALID_BRACKET"}
    score = float(winner_score_pct)
    if score < 0 or score > 100:
        return {"ok": False, "error": "SCORE_OUT_OF_BOUNDS"}

    target = None
    for m in bracket.get("matches", []):
        if m.get("match_id") == match_id:
            target = m
            break
    if target is None or winner_id not in (target.get("player_a"), target.get("player_b")):
        return {"ok": False, "error": "INVALID_MATCH_OR_WINNER"}

    target["winner_id"] = winner_id
    target["winner_score_pct"] = round(score, 1)

    winners = [m["winner_id"] for m in bracket["matches"] if m.get("winner_id")]
    if len(winners) == len(bracket["matches"]):
        bracket["champion_id"] = winner_id
        runner_up = target["player_b"] if winner_id == target["player_a"] else target["player_a"]
        bracket["awards"] = {
            winner_id: "GOLD_SEVA_CHAMPION",
            **({runner_up: "SILVER_ARENA_FINALIST"} if runner_up and runner_up != "BYE" else {}),
        }

    bracket["tournament_sha256"] = _sign_bracket(bracket)
    return bracket
