"""
G156: Multilingual Hindi/English/Regional Audio & TTS Offline Pack Manifest Verifier
Verifies offline TTS/audio packs (<= 20 MiB) with deterministic SHA-256 track seals
chained to G155 centre resilience continuity certificates.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List

SUPPORTED_LOCALES = {"hi-IN", "en-IN", "ta-IN", "te-IN", "bn-IN", "mr-IN"}
MAX_PACK_BYTES = 20_971_520


def _seal_pack(payload: Dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "pack_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _is_sha256(val: Any) -> bool:
    s = str(val or "").strip().lower()
    return len(s) == 64 and all(c in "0123456789abcdef" for c in s)


def verify_multilingual_audio_pack(
    center_id: str,
    resilience_cert_sha256: str,
    audio_tracks: List[Dict[str, Any]],
) -> Dict[str, Any]:
    cid = str(center_id or "").strip().upper()
    if (
        not cid
        or not _is_sha256(resilience_cert_sha256)
        or not isinstance(audio_tracks, list)
        or len(audio_tracks) == 0
    ):
        return {"ok": False, "error": "INVALID_AUDIO_PACK_INPUT"}

    normalized: List[Dict[str, Any]] = []
    locales = set()
    total_bytes = 0

    for t in audio_tracks:
        if not isinstance(t, dict):
            return {"ok": False, "error": "INVALID_AUDIO_TRACK_RECORD"}
        tid = str(t.get("track_id") or "").strip()
        locale = str(t.get("locale") or "").strip()
        bsize = int(t.get("byte_size", 0) or 0)
        tsha = str(t.get("track_sha256") or "").strip().lower()
        if not tid or locale not in SUPPORTED_LOCALES or bsize <= 0 or not _is_sha256(tsha):
            return {"ok": False, "error": "INVALID_AUDIO_TRACK_METADATA"}
        total_bytes += bsize
        locales.add(locale)
        normalized.append(
            {
                "track_id": tid,
                "locale": locale,
                "byte_size": bsize,
                "track_sha256": tsha,
            }
        )

    if total_bytes > MAX_PACK_BYTES:
        return {"ok": False, "error": "AUDIO_PACK_EXCEEDS_20_MIB"}

    ordered_tracks = sorted(normalized, key=lambda x: x["track_id"])
    sorted_locales = sorted(locales)
    pack_id = f"AUDPK-{cid}-{len(ordered_tracks)}T"

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.multilingual.audio.pack.v1",
        "pack_id": pack_id,
        "center_id": cid,
        "resilience_cert_sha256": str(resilience_cert_sha256).strip().lower(),
        "track_count": len(ordered_tracks),
        "locales_covered": sorted_locales,
        "total_bytes": total_bytes,
        "tracks": ordered_tracks,
        "pack_status": "AUDIO_PACK_VERIFIED",
        "offline_only": True,
        "zero_external_urls": True,
    }
    result["pack_sha256"] = _seal_pack(result)
    return result


def verify_audio_pack_seal(pack: Dict[str, Any]) -> bool:
    if not pack.get("ok") or not pack.get("pack_sha256"):
        return False
    if _seal_pack(pack) != pack["pack_sha256"]:
        return False
    if int(pack.get("total_bytes", 0)) <= 0 or int(pack.get("total_bytes", 0)) > MAX_PACK_BYTES:
        return False
    if int(pack.get("track_count", 0)) <= 0:
        return False
    return True
