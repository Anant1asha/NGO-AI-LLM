"""
AashaAssetVaultPacker & WebGL2 Memory Guardrails
Base64-encodes binary assets (Draco .glb, draco_wasm_wrapper.js, draco_decoder.wasm,
AVIF/WebP scenes, Lottie JSONs, mono Opus audio), emits runtime Blob-URL hydration
via URL.createObjectURL(new Blob(...)), and enforces WebGL2 geometry.dispose(),
material.dispose(), and ImageBitmap.close() cleanup on scene transitions.
"""
from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class PackedVaultAsset:
    asset_id: str
    mime_type: str
    b64_data: str
    raw_bytes: int
    sha256: str


class AashaAssetVaultPacker:
    """Packs offline binary/WASM/media assets into Blob-URL-hydrated JSON+JS payloads."""

    def __init__(self) -> None:
        self._assets: List[PackedVaultAsset] = []

    def add_bytes(self, asset_id: str, mime_type: str, raw: bytes) -> PackedVaultAsset:
        aid = str(asset_id or "").strip()
        if not aid or not mime_type or not isinstance(raw, (bytes, bytearray)):
            raise ValueError("Invalid asset for AashaAssetVaultPacker")
        raw_bytes_data = bytes(raw)
        b64 = base64.b64encode(raw_bytes_data).decode("ascii")
        digest = hashlib.sha256(raw_bytes_data).hexdigest()
        item = PackedVaultAsset(
            asset_id=aid,
            mime_type=mime_type,
            b64_data=b64,
            raw_bytes=len(raw_bytes_data),
            sha256=digest,
        )
        self._assets.append(item)
        return item

    def total_raw_bytes(self) -> int:
        return sum(a.raw_bytes for a in self._assets)

    def build_manifest(self) -> Dict[str, Any]:
        return {
            "schema_version": "aasha.asset.vault.v1",
            "asset_count": len(self._assets),
            "total_raw_bytes": self.total_raw_bytes(),
            "assets": [
                {
                    "asset_id": a.asset_id,
                    "mime_type": a.mime_type,
                    "b64": a.b64_data,
                    "raw_bytes": a.raw_bytes,
                    "sha256": a.sha256,
                }
                for a in self._assets
            ],
        }

    def emit_runtime_hydrator_js(self) -> str:
        manifest_json = json.dumps(self.build_manifest(), ensure_ascii=False)
        return (
            "const AASHA_VAULT_MANIFEST = " + manifest_json + ";\n"
            "const AASHA_BLOB_REGISTRY = new Map();\n"
            "const AASHA_ACTIVE_BITMAPS = [];\n"
            "const AASHA_ACTIVE_MESHES = [];\n"
            "function hydrateAashaAssetVault() {\n"
            "  for (const item of AASHA_VAULT_MANIFEST.assets) {\n"
            "    if (AASHA_BLOB_REGISTRY.has(item.asset_id)) continue;\n"
            "    const bin = typeof atob === 'function' ? atob(item.b64) : '';\n"
            "    const bytes = new Uint8Array(bin.length);\n"
            "    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);\n"
            "    const blobUrl = URL.createObjectURL(new Blob([bytes], { type: item.mime_type }));\n"
            "    AASHA_BLOB_REGISTRY.set(item.asset_id, blobUrl);\n"
            "  }\n"
            "  return AASHA_BLOB_REGISTRY;\n"
            "}\n"
            "function verifyWebGL2Context(canvas) {\n"
            "  if (!canvas || typeof canvas.getContext !== 'function') return null;\n"
            "  return canvas.getContext('webgl2', { antialias: true, powerPreference: 'low-power' });\n"
            "}\n"
            "function cleanupAashaSceneResources() {\n"
            "  for (const mesh of AASHA_ACTIVE_MESHES) {\n"
            "    if (mesh && mesh.geometry && typeof mesh.geometry.dispose === 'function') mesh.geometry.dispose();\n"
            "    if (mesh && mesh.material && typeof mesh.material.dispose === 'function') mesh.material.dispose();\n"
            "  }\n"
            "  AASHA_ACTIVE_MESHES.length = 0;\n"
            "  for (const bmp of AASHA_ACTIVE_BITMAPS) {\n"
            "    if (bmp && typeof bmp.close === 'function') bmp.close();\n"
            "    else if (typeof ImageBitmap !== 'undefined' && typeof ImageBitmap.close === 'function') ImageBitmap.close();\n"
            "  }\n"
            "  AASHA_ACTIVE_BITMAPS.length = 0;\n"
            "  for (const url of AASHA_BLOB_REGISTRY.values()) {\n"
            "    if (typeof URL !== 'undefined' && typeof URL.revokeObjectURL === 'function') URL.revokeObjectURL(url);\n"
            "  }\n"
            "  AASHA_BLOB_REGISTRY.clear();\n"
            "}\n"
        )
