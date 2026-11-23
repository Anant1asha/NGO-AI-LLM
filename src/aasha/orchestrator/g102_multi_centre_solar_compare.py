"""
G102: Offline Multi-Centre Solar Federation Compare
Compares weekly solar health & mastery rollups across multiple rural AASHA
centres, ranks resilience, flags low-battery centres, and signs a SHA-256
federation comparison receipt with zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def compare_multi_centre_solar_rollups(rollups: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not isinstance(rollups, list) or len(rollups) < 2:
        return {"ok": False, "error": "MIN_TWO_CENTRES_REQUIRED"}

    ranked: List[Dict[str, Any]] = []
    at_risk: List[str] = []
    seen_centres = set()

    for r in rollups:
        cid = str(r.get("center_id", "")).strip()
        if not cid or cid in seen_centres:
            continue
        seen_centres.add(cid)
        bat = float(r.get("battery_pct", 0.0))
        mastery = float(r.get("avg_mastery_pct", 0.0))
        resilience_score = round(bat * 0.4 + mastery * 0.6, 2)
        if bat < 30.0:
            at_risk.append(cid)
        ranked.append({
            "center_id": cid,
            "battery_pct": round(bat, 1),
            "avg_mastery_pct": round(mastery, 1),
            "active_learners": int(r.get("active_learners", 0)),
            "resilience_score": resilience_score,
        })

    if len(ranked) < 2:
        return {"ok": False, "error": "MIN_TWO_UNIQUE_CENTRES_REQUIRED"}

    ranked.sort(key=lambda x: x["resilience_score"], reverse=True)
    summary: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.federation.solar.compare.v1",
        "centres_compared": len(ranked),
        "top_centre_id": ranked[0]["center_id"],
        "at_risk_centres": at_risk,
        "ranked_centres": ranked,
        "offline_only": True,
        "zero_external_urls": True,
    }
    summary["federation_compare_sha256"] = hashlib.sha256(
        json.dumps(summary, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return summary
