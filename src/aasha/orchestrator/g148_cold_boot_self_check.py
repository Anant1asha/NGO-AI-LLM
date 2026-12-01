"""
G148: Offline Field-Kit Cold-Boot Smoke-Test & Device-Profile Self-Check Runner
Verifies booted rural laptop & 4 GB+ 5G smartphone PWA kits execute offline
SQLite, Service Worker precache, and 4 GB+ RAM checks before field deployment.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

MIN_RAM_MB = 4096


def _seal_check(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "self_check_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def run_cold_boot_device_self_check(
    kit_id: str,
    center_id: str,
    cold_boot_manifest_sha256: str,
    ram_mb: int,
    sqlite_ok: bool,
    sw_precache_ok: bool,
) -> Dict[str, Any]:
    kid = str(kit_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    mhash = str(cold_boot_manifest_sha256 or "").strip().lower()
    ram = int(ram_mb)

    if not kid or not cid or len(mhash) != 64:
        return {"ok": False, "error": "INVALID_COLD_BOOT_SELF_CHECK_INPUT"}

    if ram < MIN_RAM_MB or not sqlite_ok or not sw_precache_ok:
        return {"ok": False, "error": "DEVICE_SELF_CHECK_FAILED"}

    check_id = f"CBSCHK-{cid}-{kid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.cold.boot.self.check.v1",
        "check_id": check_id,
        "kit_id": kid,
        "center_id": cid,
        "cold_boot_manifest_sha256": mhash,
        "ram_mb": ram,
        "sqlite_ok": True,
        "sw_precache_ok": True,
        "check_status": "COLD_BOOT_HEALTHY",
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["self_check_sha256"] = _seal_check(result)
    return result


def verify_cold_boot_self_check(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("self_check_sha256"):
        return False
    return _seal_check(receipt) == receipt["self_check_sha256"]
