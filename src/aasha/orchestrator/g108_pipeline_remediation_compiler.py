"""
G108: Offline 7-Agent Pipeline Remediation Pack Compiler Bridge
Bridges G104 bilingual remediation exports into self-contained offline HTML5
modules (<= 20 MiB, 0 external URLs) with SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from src.aasha.orchestrator.g104_remediation_lesson_export import (
    export_remediation_lesson_pack_from_dispatch,
)

MAX_CHILD_HTML_BYTES = 20_971_520
_EXT_URL_RE = re.compile(r"https?://", re.IGNORECASE)


def compile_remediation_html5_module(
    export_id: str,
    center_id: str,
    chapter_id: str,
    hotspot_nodes: List[str],
    output_dir: Path | str,
) -> Dict[str, Any]:
    pack = export_remediation_lesson_pack_from_dispatch(
        dispatch_id=f"DISP-{center_id}-{chapter_id}",
        center_id=center_id,
        chapter_id=chapter_id,
        hotspot_nodes=hotspot_nodes,
    )
    if not pack.get("ok"):
        return pack

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_ch = re.sub(r"[^A-Za-z0-9_-]+", "_", chapter_id)
    html_path = out_dir / f"{safe_ch}_Remediation_v5.html"

    exercises_html = "\n".join(
        f"<li><strong>{html.escape(ex['node_id'])}</strong>: "
        f"{html.escape(ex['prompt_hi'])} / {html.escape(ex['prompt_en'])}</li>"
        for ex in pack["exercises"]
    )
    doc = f"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>AASHA Remediation: {html.escape(chapter_id)}</title>
<style>body{{font-family:system-ui,sans-serif;margin:20px;background:#f8fafc;color:#0f172a;}}</style>
</head>
<body>
<h1>अध्याय उपचारात्मक मॉड्यूल / {html.escape(chapter_id)}</h1>
<p>Export: <code>{html.escape(export_id)}</code> • Center: <code>{html.escape(center_id)}</code></p>
<ol>{exercises_html}</ol>
</body>
</html>
"""
    html_path.write_text(doc, encoding="utf-8")
    raw_bytes = html_path.read_bytes()
    html_bytes = len(raw_bytes)
    zero_ext = not bool(_EXT_URL_RE.search(doc))
    if html_bytes > MAX_CHILD_HTML_BYTES or not zero_ext:
        return {"ok": False, "error": "HTML5_INVARIANT_VIOLATION"}

    result: Dict[str, Any] = {
        "ok": True,
        "schema_version": "aasha.pipeline.remediation.compile.v1",
        "compile_id": f"CMP-{center_id.upper()}-{safe_ch.upper()}",
        "export_id": export_id,
        "center_id": center_id,
        "chapter_id": chapter_id,
        "html_filename": html_path.name,
        "html_path": str(html_path),
        "html_bytes": html_bytes,
        "under_20mib": True,
        "zero_external_urls": zero_ext,
        "offline_only": True,
    }
    result["compiled_sha256"] = hashlib.sha256(
        json.dumps(result, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return result
