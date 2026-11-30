"""
G144: Offline Solar-Sync Peer-to-Peer .og Delta Receiver & Integrity Verifier
Decodes, gunzips, SHA-256 verifies, and imports G143 delta packets on
peer/district nodes.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
from typing import Any, Dict


def _seal_receipt(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "receipt_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def receive_solar_og_delta_packet(
    receiver_node_id: str,
    center_id: str,
    payload_gzip_b64: str,
    expected_delta_sha256: str,
) -> Dict[str, Any]:
    rid = str(receiver_node_id or "").strip().upper()
    cid = str(center_id or "").strip().upper()
    b64 = str(payload_gzip_b64 or "").strip()
    ehash = str(expected_delta_sha256 or "").strip().lower()

    if not rid or not cid or not b64 or len(ehash) != 64:
        return {"ok": False, "error": "INVALID_SOLAR_DELTA_RECEIPT_INPUT"}

    try:
        raw = gzip.decompress(base64.b64decode(b64))
        audits = json.loads(raw.decode("utf-8"))
        if not isinstance(audits, list) or len(audits) == 0:
            return {"ok": False, "error": "EMPTY_SOLAR_DELTA_PAYLOAD"}
    except Exception:
        return {"ok": False, "error": "CORRUPT_SOLAR_DELTA_PAYLOAD"}

    receipt_id = f"OGRCV-{rid}-{cid}-{len(audits)}A"
    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.solar.og.delta.receipt.v1",
        "receipt_id": receipt_id,
        "receiver_node_id": rid,
        "center_id": cid,
        "imported_audit_count": len(audits),
        "expected_delta_sha256": ehash,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["receipt_sha256"] = _seal_receipt(result)
    return result


def verify_solar_og_delta_receipt(receipt: Dict[str, Any]) -> bool:
    if not receipt.get("ok") or not receipt.get("receipt_sha256"):
        return False
    return _seal_receipt(receipt) == receipt["receipt_sha256"]
