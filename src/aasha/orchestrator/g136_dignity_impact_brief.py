"""
G136: Offline Teacher-to-Board Dignity Impact Brief Generator
Synthesizes certified G135 centre cohort exports into non-technical,
bilingual (Hindi + English) dignity-first board impact briefs with SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_brief(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "brief_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_dignity_impact_board_brief(
    center_id: str,
    record_count: int,
    total_seva_xp: int,
    avg_streak_days: float,
    export_sha256: str,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    rc = int(record_count)
    xp = int(total_seva_xp)
    avg = round(float(avg_streak_days), 2)
    ehash = str(export_sha256 or "").strip().lower()

    if not cid or rc <= 0 or xp < 0 or avg <= 0 or len(ehash) != 64:
        return {"ok": False, "error": "INVALID_DIGNITY_BRIEF_INPUT"}

    brief_id = f"DBRF-{cid}-{rc}R"
    story_hi = (
        f"गरिमा के साथ सीखना ({cid}): {rc} विद्यार्थियों ने औसतन {avg} दिन की नियमित उपस्थिति "
        f"निभाकर {xp} सेवा XP अर्जित किए — यह सहायता नहीं, आत्मनिर्भर प्रगति का प्रमाण है।"
    )
    story_en = (
        f"Learning with Dignity ({cid}): {rc} learners sustained an average {avg}-day streak "
        f"and earned {xp} Seva XP through active mastery — measurable agency, not charity."
    )

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.dignity.board.brief.v1",
        "brief_id": brief_id,
        "center_id": cid,
        "record_count": rc,
        "total_seva_xp": xp,
        "avg_streak_days": avg,
        "export_sha256": ehash,
        "story_hi": story_hi,
        "story_en": story_en,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["brief_sha256"] = _seal_brief(result)
    return result


def verify_dignity_impact_board_brief(brief: Dict[str, Any]) -> bool:
    if not brief.get("ok") or not brief.get("brief_sha256"):
        return False
    return _seal_brief(brief) == brief["brief_sha256"]
