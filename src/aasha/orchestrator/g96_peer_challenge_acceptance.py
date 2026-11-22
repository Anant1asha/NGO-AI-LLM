"""
G96: Offline Student Peer Challenge Acceptance, ELO Update & Queue Reconciliation
Accepts an offline LAN/QR peer Arena challenge invite, computes deterministic
head-to-head winner, XP/ELO deltas, and reconciles offline-queued peer matches
into the Centre Server ledger with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, Iterable, List, Tuple


def compute_elo_update(
    challenger_elo: float,
    responder_elo: float,
    challenger_score_pct: float,
    responder_score_pct: float,
    k_factor: float = 24.0,
) -> Tuple[float, float, float]:
    """Deterministic offline ELO rating update for 1v1 peer Arena duels."""
    expected_c = 1.0 / (1.0 + 10.0 ** ((responder_elo - challenger_elo) / 400.0))
    if responder_score_pct > challenger_score_pct:
        actual_c = 0.0
    elif challenger_score_pct > responder_score_pct:
        actual_c = 1.0
    else:
        actual_c = 0.5
    delta_c = round(k_factor * (actual_c - expected_c), 1)
    return round(challenger_elo + delta_c, 1), round(responder_elo - delta_c, 1), abs(delta_c)


def accept_and_merge_peer_challenge(
    invite_code: str,
    challenger_id: str,
    challenger_score_pct: float,
    responder_id: str,
    responder_score_pct: float,
    chapter_id: str,
    genre_id: str = "GENRE-CRICKET-STRATEGY-ARENA",
    challenger_elo: float = 1200.0,
    responder_elo: float = 1200.0,
) -> Dict[str, Any]:
    inv = str(invite_code or "").strip()
    cid = str(challenger_id or "").strip()
    rid = str(responder_id or "").strip()
    chid = str(chapter_id or "").strip()
    if not inv or not cid or not rid or not chid:
        return {"ok": False, "error": "INVITE_CHALLENGER_RESPONDER_AND_CHAPTER_REQUIRED"}
    if cid == rid:
        return {"ok": False, "error": "SELF_CHALLENGE_NOT_ALLOWED"}

    c_raw = float(challenger_score_pct)
    r_raw = float(responder_score_pct)
    if c_raw < 0 or c_raw > 100 or r_raw < 0 or r_raw > 100:
        return {"ok": False, "error": "SCORE_OUT_OF_BOUNDS"}

    c_score = round(c_raw, 1)
    r_score = round(r_raw, 1)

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

    new_c_elo, new_r_elo, elo_delta = compute_elo_update(
        challenger_elo=challenger_elo,
        responder_elo=responder_elo,
        challenger_score_pct=c_score,
        responder_score_pct=r_score,
    )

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
        "challenger_new_elo": new_c_elo,
        "responder_new_elo": new_r_elo,
        "offline_only": True,
        "zero_external_urls": True,
    }
    receipt["acceptance_sha256"] = hashlib.sha256(
        json.dumps(receipt, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return receipt


def reconcile_offline_peer_queue(queued_matches: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Deduplicate and merge a batch of offline-queued peer challenge acceptances."""
    seen_pairs = set()
    accepted: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    elo_ratings: Dict[str, float] = {}

    for item in queued_matches:
        inv = str(item.get("invite_code", "")).strip()
        cid = str(item.get("challenger_id", "")).strip()
        rid = str(item.get("responder_id", "")).strip()
        pair_key = (inv, rid)
        if inv and rid and pair_key in seen_pairs:
            rejected.append({"invite_code": inv, "responder_id": rid, "error": "DUPLICATE_CHALLENGE_ACCEPTANCE"})
            continue

        c_elo = elo_ratings.get(cid, 1200.0)
        r_elo = elo_ratings.get(rid, 1200.0)
        res = accept_and_merge_peer_challenge(
            invite_code=inv,
            challenger_id=cid,
            challenger_score_pct=float(item.get("challenger_score_pct", 0)),
            responder_id=rid,
            responder_score_pct=float(item.get("responder_score_pct", 0)),
            chapter_id=str(item.get("chapter_id", "")).strip(),
            genre_id=str(item.get("genre_id", "GENRE-CRICKET-STRATEGY-ARENA")).strip(),
            challenger_elo=c_elo,
            responder_elo=r_elo,
        )
        if not res.get("ok"):
            rejected.append({"invite_code": inv, "responder_id": rid, "error": res.get("error")})
            continue
        seen_pairs.add(pair_key)
        elo_ratings[cid] = res["challenger_new_elo"]
        elo_ratings[rid] = res["responder_new_elo"]
        accepted.append(res)

    return {
        "ok": True,
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "rejected": rejected,
        "elo_ratings": elo_ratings,
    }
