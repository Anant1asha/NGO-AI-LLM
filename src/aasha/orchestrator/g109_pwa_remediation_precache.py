"""
G109: Offline Student PWA Remediation Module Precache Sync
Builds and verifies a deterministic offline Service Worker precache manifest
for compiled G108 remediation HTML5 modules (<= 20 MiB per child HTML, 0 URLs).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

MAX_CHILD_HTML_BYTES = 20_971_520


def _sign_precache(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "precache_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def build_pwa_remediation_precache_manifest(
    center_id: str,
    student_id: str,
    compiled_packs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip()
    sid = str(student_id or "").strip()
    if not cid or not sid:
        return {"ok": False, "error": "CENTER_AND_STUDENT_REQUIRED"}
    if not compiled_packs:
        return {"ok": False, "error": "NO_COMPILED_PACKS_FOUND"}

    entries: List[Dict[str, Any]] = []
    total_bytes = 0
    for p in compiled_packs:
        fname = str(p.get("html_filename", "")).strip()
        hbytes = int(p.get("html_bytes", 0))
        zero_ext = bool(p.get("zero_external_urls", False))
        if not fname or hbytes <= 0 or hbytes > MAX_CHILD_HTML_BYTES or not zero_ext:
            return {"ok": False, "error": "INVALID_COMPILED_PACK_INVARIANT"}
        total_bytes += hbytes
        entries.append({
            "html_filename": fname,
            "html_bytes": hbytes,
            "compiled_sha256": str(p.get("compiled_sha256", "")),
        })

    manifest: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.pwa.remediation.precache.v1",
        "precache_id": f"PRE-{cid.upper()}-{sid.upper()}",
        "center_id": cid,
        "student_id": sid,
        "pack_count": len(entries),
        "total_bytes": total_bytes,
        "entries": entries,
        "offline_only": True,
        "zero_external_urls": True,
    }
    manifest["precache_sha256"] = _sign_precache(manifest)
    return manifest


def verify_pwa_remediation_precache_manifest(manifest: Dict[str, Any]) -> bool:
    if not manifest.get("ok") or not manifest.get("precache_sha256"):
        return False
    return _sign_precache(manifest) == manifest["precache_sha256"]
