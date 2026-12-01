"""
G149: Offline Field-Deployment Readiness Sign-Off Ledger
Chains G146 (dec2026_mvp_release_gates), G147 (facilitator_cold_boot_manifests),
and G148 (cold_boot_device_self_checks) into a facilitator field sign-off certificate.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_signoff(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "signoff_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def issue_field_deployment_signoff(
    facilitator_id: str,
    center_id: str,
    kit_id: str,
    release_gate_sha256: str,
    cold_boot_manifest_sha256: str,
    self_check_sha256: str,
) -> Dict[str, Any]:
    fid = str(facilitator_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    kid = str(kit_id or "").strip().upper()
    h146 = str(release_gate_sha256 or "").strip().lower()
    h147 = str(cold_boot_manifest_sha256 or "").strip().lower()
    h148 = str(self_check_sha256 or "").strip().lower()

    if not fid or not cid or not kid or len(h146) != 64 or len(h147) != 64 or len(h148) != 64:
        return {"ok": False, "error": "INVALID_FIELD_SIGNOFF_INPUT"}

    signoff_id = f"FSO-{cid}-{kid}-{fid}"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.field.deployment.signoff.v1",
        "signoff_id": signoff_id,
        "facilitator_id": fid,
        "center_id": cid,
        "kit_id": kid,
        "release_gate_sha256": h146,
        "cold_boot_manifest_sha256": h147,
        "self_check_sha256": h148,
        "chained_stages": ["G146", "G147", "G148", "G149"],
        "deployment_status": "FIELD_READY_SIGNED_OFF",
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["signoff_sha256"] = _seal_signoff(result)
    return result


def verify_field_deployment_signoff(doc: Dict[str, Any]) -> bool:
    if not doc.get("ok") or not doc.get("signoff_sha256"):
        return False
    return _seal_signoff(doc) == doc["signoff_sha256"]
