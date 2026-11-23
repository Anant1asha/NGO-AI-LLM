"""
G103: Offline District Solar Dispatch & Remediation Plan
Generates prioritized field-support & battery remediation dispatch plans for
at-risk rural AASHA centres with SHA-256 verification and zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def _sign_dispatch(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "dispatch_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_district_solar_dispatch_plan(
    district_id: str,
    week_label: str,
    centres: List[Dict[str, Any]],
) -> Dict[str, Any]:
    did = str(district_id or "").strip()
    wk = str(week_label or "").strip()
    if not did or not wk:
        return {"ok": False, "error": "DISTRICT_AND_WEEK_REQUIRED"}

    tickets: List[Dict[str, Any]] = []
    for c in centres or []:
        cid = str(c.get("center_id", "")).strip()
        if not cid:
            continue
        bat = float(c.get("battery_pct", 100.0))
        mastery = float(c.get("avg_mastery_pct", 100.0))
        if bat < 0 or bat > 100 or mastery < 0 or mastery > 100:
            return {"ok": False, "error": "PERCENTAGE_OUT_OF_BOUNDS"}
        if bat < 20.0:
            tickets.append({
                "center_id": cid,
                "priority_tier": "P1_CRITICAL",
                "action_code": "SOLAR_PANEL_CHECK_AND_BATTERY_SWAP",
                "battery_pct": round(bat, 1),
            })
        elif bat < 30.0:
            tickets.append({
                "center_id": cid,
                "priority_tier": "P2_HIGH",
                "action_code": "CONSERVE_POWER_SYNC_WINDOW",
                "battery_pct": round(bat, 1),
            })
        elif mastery < 70.0:
            tickets.append({
                "center_id": cid,
                "priority_tier": "P3_PEDAGOGY",
                "action_code": "PEDAGOGY_MENTOR_VISIT",
                "battery_pct": round(bat, 1),
            })

    plan: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.district.solar.dispatch.v1",
        "district_id": did,
        "week_label": wk,
        "tickets_count": len(tickets),
        "tickets": tickets,
        "offline_only": True,
        "zero_external_urls": True,
    }
    plan["dispatch_sha256"] = _sign_dispatch(plan)
    return plan


def verify_solar_dispatch_plan(plan: Dict[str, Any]) -> bool:
    if not plan.get("ok") or not plan.get("dispatch_sha256"):
        return False
    return _sign_dispatch(plan) == plan["dispatch_sha256"]
