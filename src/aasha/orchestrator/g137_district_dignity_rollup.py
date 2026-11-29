"""
G137: Multi-Centre District Dignity Rollup & Peer Equity Benchmark
Aggregates G136 teacher-to-board dignity briefs across centres into an
offline district equity scorecard with parity index & SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _seal_rollup(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "rollup_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_district_dignity_equity_rollup(
    district_id: str,
    briefs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    did = str(district_id or "").strip().upper()
    if not did or not isinstance(briefs, list) or len(briefs) == 0:
        return {"ok": False, "error": "INVALID_DISTRICT_ROLLUP_INPUT"}

    total_learners = 0
    total_seva_xp = 0
    streaks: List[float] = []
    for b in briefs:
        rc = int(b.get("record_count", b.get("recordCount", 0)))
        xp = int(b.get("total_seva_xp", b.get("totalSevaXp", 0)))
        avg = float(b.get("avg_streak_days", b.get("avgStreakDays", 0.0)))
        if rc <= 0 or avg <= 0:
            return {"ok": False, "error": "INVALID_DISTRICT_ROLLUP_INPUT"}
        total_learners += rc
        total_seva_xp += xp
        streaks.append(avg)

    centre_count = len(briefs)
    mean_streak_days = round(sum(streaks) / centre_count, 2)
    min_s = min(streaks)
    max_s = max(streaks)
    equity_parity_score = round(min_s / max_s, 4) if max_s > 0 else 0.0

    rollup_id = f"DDRP-{did}-{centre_count}C"
    summary_hi = (
        f"जिला गरिमा समता रिपोर्ट ({did}): {centre_count} केंद्रों के {total_learners} विद्यार्थियों ने "
        f"औसतन {mean_streak_days} दिन उपस्थिति के साथ {total_seva_xp} सेवा XP अर्जित किए (समता सूचकांक: {equity_parity_score})।"
    )
    summary_en = (
        f"District Dignity Equity Rollup ({did}): {total_learners} learners across {centre_count} centres "
        f"earned {total_seva_xp} Seva XP (mean streak {mean_streak_days}d, parity index {equity_parity_score})."
    )

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.district.dignity.rollup.v1",
        "rollup_id": rollup_id,
        "district_id": did,
        "centre_count": centre_count,
        "total_learners": total_learners,
        "total_seva_xp": total_seva_xp,
        "mean_streak_days": mean_streak_days,
        "equity_parity_score": equity_parity_score,
        "summary_hi": summary_hi,
        "summary_en": summary_en,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["rollup_sha256"] = _seal_rollup(result)
    return result


def verify_district_dignity_rollup(rollup: Dict[str, Any]) -> bool:
    if not rollup.get("ok") or not rollup.get("rollup_sha256"):
        return False
    return _seal_rollup(rollup) == rollup["rollup_sha256"]
