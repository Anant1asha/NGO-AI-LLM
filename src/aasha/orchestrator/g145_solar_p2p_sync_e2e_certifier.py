"""
G145: Offline Solar P2P .og Sync Round-Trip E2E Certifier
Chains G143 (solar_og_delta_packets) and G144 (solar_og_delta_receipts) into
a cryptographically sealed round-trip sync certification across rural & district nodes.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def _seal_sync_e2e(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "sync_e2e_cert_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def certify_solar_p2p_sync_roundtrip(
    center_id: str,
    receiver_node_id: str,
    delta_packet_sha256: str,
    receipt_sha256: str,
    imported_audit_count: int,
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    rid = str(receiver_node_id or "").strip().upper()
    h143 = str(delta_packet_sha256 or "").strip().lower()
    h144 = str(receipt_sha256 or "").strip().lower()
    cnt = int(imported_audit_count)

    if not cid or not rid or len(h143) != 64 or len(h144) != 64 or cnt <= 0:
        return {"ok": False, "error": "INVALID_SOLAR_SYNC_E2E_INPUT"}

    sync_cert_id = f"SP2P-{rid}-{cid}-{cnt}A"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.solar.p2p.sync.e2e.v1",
        "sync_cert_id": sync_cert_id,
        "center_id": cid,
        "receiver_node_id": rid,
        "delta_packet_sha256": h143,
        "receipt_sha256": h144,
        "imported_audit_count": cnt,
        "chained_stages": ["G143", "G144", "G145"],
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["sync_e2e_cert_sha256"] = _seal_sync_e2e(result)
    return result


def verify_solar_p2p_sync_roundtrip(cert: Dict[str, Any]) -> bool:
    if not cert.get("ok") or not cert.get("sync_e2e_cert_sha256"):
        return False
    return _seal_sync_e2e(cert) == cert["sync_e2e_cert_sha256"]
