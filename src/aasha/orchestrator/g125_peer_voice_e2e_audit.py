"""
G125: Offline Peer Voice Challenge Full End-to-End Audit
Chains G121 (Peer Voice Battle) -> G122 (Centre Elo Leaderboard)
-> G123 (Parent Voice QR Badge) -> G124 (Parent QR Verifier) and seals
the full peer voice gamification pipeline with SHA-256 (0 external URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

from src.aasha.orchestrator.g121_peer_voice_challenge import (
    resolve_peer_voice_challenge,
)
from src.aasha.orchestrator.g122_centre_voice_leaderboard import (
    build_centre_voice_elo_leaderboard,
)
from src.aasha.orchestrator.g123_parent_voice_qr_badge import (
    issue_parent_voice_qr_badge,
)
from src.aasha.orchestrator.g124_parent_qr_verifier import (
    parse_and_verify_parent_vqr_payload,
)


def _seal_e2e(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "peer_e2e_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def run_peer_voice_e2e_audit(
    center_id: str,
    week_id: str,
    challenger_id: str,
    defender_id: str,
    quiz_id: str,
    challenger_score_pct: float = 92.0,
    defender_score_pct: float = 81.0,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    wid = str(week_id or "").strip().upper()
    if not cid or not wid:
        return {"ok": False, "error": "CENTER_AND_WEEK_REQUIRED"}

    battle = resolve_peer_voice_challenge(
        challenger_id=challenger_id,
        defender_id=defender_id,
        quiz_id=quiz_id,
        challenger_score_pct=challenger_score_pct,
        defender_score_pct=defender_score_pct,
    )
    if not battle.get("ok"):
        return {"ok": False, "error": battle.get("error", "G121_BATTLE_FAILED")}

    lb = build_centre_voice_elo_leaderboard(
        center_id=cid,
        week_id=wid,
        player_elos=[
            {"student_id": battle["challenger_id"], "elo": battle["challenger_elo_after"]},
            {"student_id": battle["defender_id"], "elo": battle["defender_elo_after"]},
        ],
    )
    if not lb.get("ok"):
        return {"ok": False, "error": lb.get("error", "G122_LEADERBOARD_FAILED")}

    badge = issue_parent_voice_qr_badge(
        student_id=lb["top_student_id"],
        center_id=cid,
        week_id=wid,
        elo_score=lb["top_elo"],
        rank=1,
    )
    if not badge.get("ok"):
        return {"ok": False, "error": badge.get("error", "G123_BADGE_FAILED")}

    verified = parse_and_verify_parent_vqr_payload(
        qr_payload=badge["qr_payload"],
        expected_badge_sha256=badge["badge_sha256"],
    )
    if not verified.get("ok"):
        return {"ok": False, "error": verified.get("error", "G124_VERIFIER_FAILED")}

    audit_id = f"PVE2E-{cid}-{wid}-{battle['challenger_id']}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.peer.voice.e2e.v1",
        "audit_id": audit_id,
        "center_id": cid,
        "week_id": wid,
        "challenge_id": battle["challenge_id"],
        "leaderboard_id": lb["leaderboard_id"],
        "badge_id": badge["badge_id"],
        "receipt_id": verified["receipt_id"],
        "top_student_id": lb["top_student_id"],
        "top_elo": lb["top_elo"],
        "family_verified": verified["family_verified"],
        "stages_verified": ["G121", "G122", "G123", "G124"],
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["peer_e2e_sha256"] = _seal_e2e(result)
    return result


def verify_peer_voice_e2e_audit(audit: Dict[str, Any]) -> bool:
    if not audit.get("ok") or not audit.get("peer_e2e_sha256"):
        return False
    return _seal_e2e(audit) == audit["peer_e2e_sha256"]
