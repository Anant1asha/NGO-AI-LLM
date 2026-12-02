"""
Learn Arena Assembler (Tier 1/2/3 Offline HTML5 Chapter Builder)
Assembles self-contained, zero-external-URL, <= 20 MiB HTML5 modules from:
  - design_agent.py chapter spec (Tier 1 OSS / Tier 2 PhET / Tier 3 Three.js+Draco)
  - AashaAssetVaultPacker (Blob-URL hydration + WebGL2 dispose()/close() guardrails)
  - Dual-Use Playable QA Harness (__AASHA_QA_HARNESS__) for automated control/score testing.
"""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Dict

from aasha.orchestrator.aasha_asset_vault_packer import AashaAssetVaultPacker


QUALITY_PAYLOAD_BYTES = {
    "high": 4096,
    "medium": 1024,
    "low": 256,
}


def assemble_learn_arena_html(
    design_spec: Dict[str, Any],
    output_path: Path | str,
    asset_quality: str = "high",
    extra_binary_assets: Dict[str, bytes] | None = None,
) -> Dict[str, Any]:
    quality = asset_quality if asset_quality in QUALITY_PAYLOAD_BYTES else "high"
    packer = AashaAssetVaultPacker()

    # Pack deterministic offline assets via Blob URLs (Draco WASM stub, WebP/AVIF scene, Opus audio)
    stub_size = QUALITY_PAYLOAD_BYTES[quality]
    packer.add_bytes("draco_decoder.wasm", "application/wasm", b"\x00asm\x01\x00\x00\x00" + b"\x00" * (stub_size // 4))
    packer.add_bytes("draco_wasm_wrapper.js", "application/javascript", b"self.DracoDecoderModule=function(){return{};};")
    packer.add_bytes("scene_backdrop.webp", "image/webp", b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * stub_size)
    packer.add_bytes("chapter_narration.opus", "audio/ogg", b"OggS\x00\x02" + b"\x00" * (stub_size // 2))
    packer.add_bytes("lottie_feedback.json", "application/json", json.dumps({"v": "5.9.0", "fr": 30}).encode("utf-8"))

    if extra_binary_assets:
        for asset_id, raw in extra_binary_assets.items():
            packer.add_bytes(asset_id, "application/octet-stream", raw)

    vault_js = packer.emit_runtime_hydrator_js()
    title = html.escape(f"{design_spec['chapter_id']} — {design_spec['topic']}")
    tier = html.escape(str(design_spec["tier"]))
    engine = html.escape(str(design_spec["engine"]))
    qa_json = json.dumps(design_spec.get("bilingual_qa", []), ensure_ascii=False)

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{title}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 0; background: #0f172a; color: #f8fafc; }}
    main {{ max-width: 960px; margin: 0 auto; padding: 16px; }}
    canvas {{ width: 100%; height: 280px; background: #1e293b; border-radius: 10px; display: block; }}
    .hud {{ display: flex; gap: 12px; align-items: center; margin: 12px 0; flex-wrap: wrap; }}
    button {{ padding: 8px 14px; border-radius: 8px; border: 0; background: #38bdf8; color: #0f172a; font-weight: 700; cursor: pointer; }}
  </style>
</head>
<body>
  <main>
    <h1>{title}</h1>
    <p>Tier: <strong>{tier}</strong> | Engine: <strong>{engine}</strong> | Quality: <strong>{quality}</strong></p>
    <canvas id="aasha-sim-canvas" width="640" height="360"></canvas>
    <div class="hud">
      <button id="aasha-action-btn" type="button">Run Simulation Step</button>
      <button id="aasha-transition-btn" type="button">Next Scene (Cleanup GPU)</button>
      <span id="aasha-score-readout">Score: 0</span>
    </div>
    <section id="aasha-bilingual-qa"></section>
  </main>
  <script>
{vault_js}
/*AASHA_QA_START*/
(function() {{
  const QA_STATE = {{ score: 0, ticks: 0, sceneTransitions: 0, lastAction: null }};
  const QA_BANK = {qa_json};
  window.__AASHA_QA_HARNESS__ = {{
    getState() {{ return Object.assign({{}}, QA_STATE, {{ qaCount: QA_BANK.length }}); }},
    step(action) {{
      QA_STATE.ticks += 1;
      QA_STATE.lastAction = action ? action.tool : "skip";
      if (action && action.tool === "sequence" && action.params && Array.isArray(action.params.steps)) {{
        QA_STATE.score += Math.min(200, action.params.steps.length);
      }} else if (action && (action.tool === "click" || action.tool === "drag" || action.tool === "press_key")) {{
        QA_STATE.score += 1;
      }}
      return this.getState();
    }},
    transitionScene() {{
      if (typeof cleanupAashaSceneResources === "function") cleanupAashaSceneResources();
      QA_STATE.sceneTransitions += 1;
      return this.getState();
    }}
  }};
}})();
/*AASHA_QA_END*/
if (typeof document !== "undefined") {{
  hydrateAashaAssetVault();
  const canvas = document.getElementById("aasha-sim-canvas");
  verifyWebGL2Context(canvas);
  const scoreEl = document.getElementById("aasha-score-readout");
  document.getElementById("aasha-action-btn").addEventListener("click", () => {{
    const st = window.__AASHA_QA_HARNESS__.step({{ tool: "click", params: {{ x: 100, y: 100 }} }});
    scoreEl.textContent = "Score: " + st.score;
  }});
  document.getElementById("aasha-transition-btn").addEventListener("click", () => {{
    window.__AASHA_QA_HARNESS__.transitionScene();
  }});
}}
  </script>
</body>
</html>
"""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_doc, encoding="utf-8")
    return {
        "ok": True,
        "output_path": str(out),
        "bytes": out.stat().st_size,
        "quality": quality,
        "asset_count": packer.build_manifest()["asset_count"],
    }
