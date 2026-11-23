"""
G101: Offline Solar Centre Weekly Health & Rollup Pack
Generates deterministic weekly telemetry & solar power health rollup packs
for rural AASHA centres with SHA-256 tamper detection and zero external URLs.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _sign_rollup(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "rollup_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_solar_centre_weekly_rollup(
    center_id: str,
    week_label: str,
    battery_pct: float,
    solar_yield_wh: float,
    active_learners: int,
    modules_completed: int,
    avg_mastery_pct: float,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip()
    wk = str(week_label or "").strip()
    if not cid or not wk:
        return {"ok": False, "error": "CENTER_AND_WEEK_REQUIRED"}

    bat = float(battery_pct)
    mastery = float(avg_mastery_pct)
    if bat < 0 or bat > 100 or mastery < 0 or mastery > 100:
        return {"ok": False, "error": "PERCENTAGE_OUT_OF_BOUNDS"}
    if float(solar_yield_wh) < 0 or int(active_learners) < 0 or int(modules_completed) < 0:
        return {"ok": False, "error": "NEGATIVE_METRIC_NOT_ALLOWED"}

    if bat >= 70.0:
        power_health_tier = "OPTIMAL_SOLAR"
        sync_priority = "IMMEDIATE_SYNC"
    elif bat >= 30.0:
        power_health_tier = "CONSERVE_MODE"
        sync_priority = "IMMEDIATE_SYNC"
    else:
        power_health_tier = "LOW_BATTERY_ALERT"
        sync_priority = "DEFER_TO_SOLAR_PEAK"

    rollup_id = f"SOLAR-{cid[:8].upper()}-{wk.upper()}"
    pack: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.solar.centre.rollup.v1",
        "rollup_id": rollup_id,
        "center_id": cid,
        "week_label": wk,
        "battery_pct": round(bat, 1),
        "solar_yield_wh": round(float(solar_yield_wh), 1),
        "active_learners": int(active_learners),
        "modules_completed": int(modules_completed),
        "avg_mastery_pct": round(mastery, 1),
        "power_health_tier": power_health_tier,
        "sync_priority": sync_priority,
        "offline_only": True,
        "zero_external_urls": True,
    }
    pack["rollup_sha256"] = _sign_rollup(pack)
    return pack


def verify_solar_rollup_pack(pack: Dict[str, Any]) -> bool:
    if not pack.get("ok") or not pack.get("rollup_sha256"):
        return False
    return _sign_rollup(pack) == pack["rollup_sha256"]
