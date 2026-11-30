"""
G143: Offline Solar-Sync Peer-to-Peer .og Delta Packet Bundler
Compresses certified G139-G142 adaptive mastery audits into gzipped base64
delta sync packets (<= 20 MiB) for zero-connectivity rural centres.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
from typing import Any, Dict, List


def _seal_packet(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "delta_packet_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_solar_og_delta_packet(
    center_id: str,
    audits: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    if not cid or not isinstance(audits, list) or len(audits) == 0:
        return {"ok": False, "error": "INVALID_SOLAR_DELTA_INPUT"}

    raw_bytes_data = json.dumps(audits, sort_keys=True, ensure_ascii=False).encode("utf-8")
    compressed = gzip.compress(raw_bytes_data, compresslevel=6)
    if len(compressed) > 20_971_520:
        return {"ok": False, "error": "DELTA_PACKET_EXCEEDS_20_MIB"}

    payload_b64 = base64.b64encode(compressed).decode("ascii")
    packet_id = f"OGDLT-{cid}-{len(audits)}A"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.solar.og.delta.v1",
        "packet_id": packet_id,
        "center_id": cid,
        "audit_count": len(audits),
        "raw_bytes": len(raw_bytes_data),
        "compressed_bytes": len(compressed),
        "payload_gzip_b64": payload_b64,
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["delta_packet_sha256"] = _seal_packet(result)
    return result


def verify_solar_og_delta_packet(packet: Dict[str, Any]) -> bool:
    if not packet.get("ok") or not packet.get("delta_packet_sha256"):
        return False
    if _seal_packet(packet) != packet["delta_packet_sha256"]:
        return False
    try:
        raw = gzip.decompress(base64.b64decode(packet["payload_gzip_b64"]))
        decoded = json.loads(raw.decode("utf-8"))
        return isinstance(decoded, list) and len(decoded) == packet.get("audit_count")
    except Exception:
        return False
