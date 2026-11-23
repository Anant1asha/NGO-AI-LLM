"""
G100: Offline Full Ecosystem E2E Centre-to-Parent Pipeline
Chains G95/G96 (Peer Challenge & Score Merge) -> G97 (Teacher Tournament Bracket)
-> G98 (Student Badge Mint) -> G99 (Parent Seva Certificate QR Verification)
with cryptographic SHA-256 verification and zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

from src.aasha.orchestrator.g96_peer_challenge_acceptance import accept_and_merge_peer_challenge
from src.aasha.orchestrator.g97_teacher_tournament_bracket import (
    build_offline_tournament_bracket,
    record_tournament_match_result,
)
from src.aasha.orchestrator.g98_student_tournament_qr_badge import (
    sync_offline_tournament_qr_and_mint_badge,
    verify_minted_badge_receipt,
)
from src.aasha.orchestrator.g99_parent_seva_qr_verifier import (
    issue_parent_seva_certificate_qr,
    verify_parent_seva_certificate_qr,
)


def run_full_ecosystem_centre_to_parent_e2e(
    center_id: str,
    chapter_id: str,
    challenger_id: str,
    responder_id: str,
    challenger_score_pct: float = 84.0,
    responder_score_pct: float = 94.0,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip()
    chid = str(chapter_id or "").strip()
    if not cid or not chid:
        return {"ok": False, "error": "CENTER_AND_CHAPTER_REQUIRED"}

    bracket = build_offline_tournament_bracket(cid, chid, [challenger_id, responder_id])
    if not bracket.get("ok"):
        return {"ok": False, "error": bracket.get("error")}

    peer_merge = accept_and_merge_peer_challenge(
        invite_code=f"ARENA-{chid[:8].upper()}-G100",
        challenger_id=challenger_id,
        challenger_score_pct=challenger_score_pct,
        responder_id=responder_id,
        responder_score_pct=responder_score_pct,
        chapter_id=chid,
    )
    if not peer_merge.get("ok"):
        return {"ok": False, "error": peer_merge.get("error")}

    winner_id = peer_merge["winner_id"] if peer_merge["winner_id"] != "TIE" else responder_id
    winner_score = max(float(challenger_score_pct), float(responder_score_pct))
    updated_bracket = record_tournament_match_result(bracket, "M1", winner_id, winner_score)
    if not updated_bracket.get("ok"):
        return {"ok": False, "error": updated_bracket.get("error")}

    badge = sync_offline_tournament_qr_and_mint_badge(
        student_id=winner_id,
        tournament_id=updated_bracket["tournament_id"],
        chapter_id=chid,
        rank_position=1,
        score_pct=winner_score,
    )
    if not badge.get("ok") or not verify_minted_badge_receipt(badge):
        return {"ok": False, "error": "BADGE_MINT_OR_VERIFY_FAILED"}

    cert = issue_parent_seva_certificate_qr(
        student_id=winner_id,
        badge_id=badge["badge_id"],
        chapter_id=chid,
        badge_tier=badge["badge_tier"],
        xp_awarded=badge["xp_awarded"],
        center_id=cid,
    )
    cert_ver = verify_parent_seva_certificate_qr(cert, expected_sha256=cert.get("certificate_sha256"))
    if not cert_ver.get("verified"):
        return {"ok": False, "error": cert_ver.get("error")}

    summary: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.ecosystem.g100.e2e.v1",
        "center_id": cid,
        "chapter_id": chid,
        "champion_id": winner_id,
        "peer_acceptance_sha256": peer_merge["acceptance_sha256"],
        "tournament_sha256": updated_bracket["tournament_sha256"],
        "badge_sha256": badge["badge_sha256"],
        "certificate_sha256": cert["certificate_sha256"],
        "all_stages_verified": True,
        "offline_only": True,
        "zero_external_urls": True,
    }
    summary["ecosystem_e2e_sha256"] = hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return summary
