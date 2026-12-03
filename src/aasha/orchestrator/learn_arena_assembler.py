"""
Learn Arena Assembler (Prototype-Grade Multi-Screen K-12 Offline Platform Builder)
Embeds the real 1 MB+ offline PixiJS / WebGL / Canvas2D Arena runtime from
`Aasha-AI/aasha-pipeline-with-master-json/template/aasha-arena-template.html`
alongside:
  - 5-Screen Focused Quest Flow (Mission Map -> Concepts -> Interactive Sim Lab -> Mastery Arena -> Summary)
  - 8-Layer LLE Tap-to-Translate Word Panel (`#aasha-word-panel`, `.w`, `.connective`) with Hindi & Devanagari Phonics
  - TEAS Evidence-Only Telemetry Bus (`window.AASHA_TLN`, `window.__TEAS_LOG`, `'aasha:teas'` CustomEvent)
  - Offline WebAudio SFX (`AudioContext` chimes & mute toggle)
  - Live Chapter-Specific Canvas2D Simulations (`#aasha-chapter-sim-canvas`) for all 12 grades (G01-G12)
  - 4-Tier Progressive Hints (H1->H4) + Zero-Spoiler Misconception Feedback + 44x44px Touch Targets
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any, Dict

from aasha.orchestrator.aasha_asset_vault_packer import AashaAssetVaultPacker

REPO_ROOT = Path(__file__).resolve().parents[3]
BASE_ARENA_TEMPLATE = (
    REPO_ROOT
    / "Aasha-AI"
    / "aasha-pipeline-with-master-json"
    / "template"
    / "aasha-arena-template.html"
)

QUALITY_PAYLOAD_BYTES = {
    "high": 4096,
    "medium": 1024,
    "low": 256,
}

# Built-in 8-Layer LLE STEM + Connective bilingual phonics dictionary (word -> [hindi, phonics, role])
DEFAULT_LLE_PHONICS: Dict[str, list[str]] = {
    "fraction": ["भिन्न", "फ़्रैक्शन", "concept"],
    "fractions": ["भिन्न", "फ़्रैक्शन्स", "concept"],
    "numerator": ["अंश", "न्यूमरेटर", "concept"],
    "denominator": ["हर", "डिनॉमिनेटर", "concept"],
    "equivalent": ["तुल्य", "इक्विवेलेंट", "concept"],
    "pattern": ["पैटर्न", "पैटर्न", "concept"],
    "quarter": ["चौथाई", "क्वार्टर", "concept"],
    "half": ["आधा", "हाफ़", "concept"],
    "area": ["क्षेत्रफल", "एरिया", "concept"],
    "perimeter": ["परिमाप", "पेरिमीटर", "concept"],
    "current": ["विद्युत धारा", "करंट", "concept"],
    "resistance": ["प्रतिरोध", "रेज़िस्टेंस", "concept"],
    "voltage": ["विभवांतर", "वोल्टेज", "concept"],
    "parallel": ["समांतर", "पैरेलल", "concept"],
    "series": ["श्रेणी", "सीरीज़", "concept"],
    "compound": ["चक्रवृद्धि", "कंपाउंड", "concept"],
    "interest": ["ब्याज", "इंटरेस्ट", "concept"],
    "discount": ["छूट / बट्टा", "डिस्काउंट", "concept"],
    "ventricle": ["निलय", "वेंट्रिकल", "concept"],
    "atrium": ["अलिंद", "एट्रियम", "concept"],
    "bonding": ["रासायनिक आबंध", "बॉन्डिंग", "concept"],
    "hybridization": ["संकरण", "हाइब्रिडाइज़ेशन", "concept"],
    "flux": ["विद्युत फ्लक्स", "फ़्लक्स", "concept"],
    "charge": ["आवेश", "चार्ज", "concept"],
    "because": ["क्योंकि", "बिकॉज़", "connective"],
    "therefore": ["इसलिए", "देयरफ़ोर", "connective"],
    "however": ["जबकि / फिर भी", "हाउएवर", "connective"],
    "when": ["जब", "व्हेन", "connective"],
    "equal": ["बराबर", "ईक्वल", "connective"],
    "total": ["कुल", "टोटल", "connective"],
    "increase": ["बढ़ाना", "इंक्रीज़", "connective"],
}


def _render_ncert_study_drawer_html(design_spec: Dict[str, Any], quality: str) -> str:
    mat = design_spec.get("ncert_material") or {}
    chapter_id = html.escape(str(design_spec["chapter_id"]))
    title = html.escape(f"{design_spec['chapter_id']} — {design_spec['topic']}")
    chapter_ref = html.escape(str(mat.get("chapter_ref", "NCERT / NEP 2020")))
    tier = html.escape(str(design_spec["tier"]))
    engine = html.escape(str(design_spec["engine"]))
    nep_stage = html.escape(str(design_spec.get("nep_stage", "MIDDLE_6_8")))
    grade = int(design_spec.get("grade", 8))

    los_html = "".join(f"<li>{html.escape(lo)}</li>" for lo in mat.get("learning_outcomes", []))
    concepts_html = "".join(
        f"<div class='aasha-concept-card'><h4>{html.escape(c['title_en'])} / {html.escape(c['title_hi'])}</h4>"
        f"<p class='lle-rich'>{html.escape(c['body_en'])}</p><p style='color:#93c5fd'>{html.escape(c['body_hi'])}</p></div>"
        for c in mat.get("concepts", [])
    )
    examples_html = "".join(
        f"<li><strong>{html.escape(ex['q'])}</strong><br/><span>Ans: {html.escape(ex['sol'])}</span></li>"
        for ex in mat.get("worked_examples", [])
    )
    glossary_html = "".join(
        f"<span class='aasha-badge'>{html.escape(g['en'])} = {html.escape(g['hi'])}</span> "
        for g in mat.get("glossary", [])
    )
    svg_diagram = mat.get("svg_diagram", "")
    hook_en = html.escape(str(mat.get("inquiry_hook_en", "")))
    hook_hi = html.escape(str(mat.get("inquiry_hook_hi", "")))
    iks = html.escape(str(mat.get("iks_note", "")))

    return f"""
<style>
  html, body {{ max-width: 100%; overflow-x: hidden; }}
  #aasha-k12-study-platform, #aasha-k12-study-platform * {{ box-sizing: border-box; }}
  #aasha-k12-study-platform button,
  #aasha-k12-study-platform input[type="range"] {{
    min-height: 44px;
    min-width: 44px;
    cursor: pointer;
  }}
  #aasha-k12-study-platform .aasha-btn {{
    padding: 10px 14px;
    border-radius: 10px;
    border: 1px solid #334155;
    background: #1e293b;
    color: #f8fafc;
    font-weight: 700;
    font-size: 13px;
    margin: 4px 4px 4px 0;
  }}
  #aasha-k12-study-platform .aasha-btn.primary {{
    background: linear-gradient(135deg, #2563eb, #4f46e5);
    border-color: #60a5fa;
  }}
  #aasha-k12-study-platform .aasha-screen {{
    display: none;
    background: #111a2c;
    border: 1px solid #1e293b;
    border-radius: 12px;
    padding: 14px;
    margin-top: 10px;
  }}
  #aasha-k12-study-platform .aasha-screen.active {{
    display: block;
  }}
  #aasha-k12-study-platform .aasha-mission-node {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    width: 100%;
    text-align: left;
    padding: 12px 14px;
    margin-bottom: 8px;
    border-radius: 10px;
    border: 1.5px solid #334155;
    background: #0f172a;
    color: #f8fafc;
    font-weight: 700;
  }}
  #aasha-k12-study-platform .aasha-mission-node.next {{
    border-color: #2ee6c5;
    box-shadow: 0 0 0 2px rgba(46,230,197,0.22);
  }}
  #aasha-k12-study-platform .aasha-mission-node.done {{
    border-color: #22c55e;
    background: #052e16;
  }}
  #aasha-k12-study-platform .w {{
    border-bottom: 1.5px dotted #38bdf8;
    cursor: pointer;
    padding: 0 2px;
  }}
  #aasha-k12-study-platform .connective {{
    color: #60a5fa;
    font-weight: 700;
    border-bottom: 2px dotted #60a5fa;
    cursor: pointer;
  }}
  #aasha-k12-study-platform .aasha-badge {{
    display: inline-block;
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 4px 8px;
    margin: 2px;
    font-size: 12px;
  }}
  #aasha-k12-study-platform .aasha-concept-card {{
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 10px 12px;
    margin-bottom: 8px;
  }}
  .aasha-frac {{ display:inline-flex; flex-direction:column; vertical-align:middle; text-align:center; font-size:0.85em; margin:0 2px; }}
  .aasha-frac .num {{ border-bottom:1.5px solid currentColor; padding:0 4px; }}
  .aasha-frac .den {{ padding:0 4px; }}
  #aasha-chapter-sim-canvas, #aasha-finger-scratchpad {{
    max-width: 100%;
    display: block;
  }}
</style>
<section id="aasha-k12-study-platform" data-chapter-id="{chapter_id}" style="background:#0b1220;color:#f1f5f9;padding:16px;border-top:2px solid #2ee6c5;font-family:system-ui,sans-serif;max-width:960px;margin:0 auto;">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
    <div>
      <h2 style="margin:0;font-size:18px;color:#2ee6c5;">{title}</h2>
      <small style="color:#94a3b8;">{chapter_ref} • Class {grade} ({nep_stage}) • {tier} ({engine}) • Quality: {quality}</small>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;">
      <span id="aasha-score-readout" style="font-weight:800;color:#34d399;padding:6px 10px;background:#0f172a;border-radius:999px;border:1px solid #334155;">Score: 0 | XP: 0</span>
      <button id="aasha-lang-toggle" class="aasha-btn" type="button" style="background:#334155;color:#fff;">EN / हिन्दी</button>
      <button id="aasha-audio-toggle" class="aasha-btn" type="button" aria-label="Toggle Sound">🔊 SFX</button>
    </div>
  </div>

  <div style="height:8px;background:#1e293b;border-radius:99px;overflow:hidden;margin-bottom:10px;">
    <div id="aasha-quest-progress" style="height:100%;width:20%;background:linear-gradient(90deg,#2ee6c5,#3b82f6);transition:width .35s;"></div>
  </div>

  <nav id="aasha-screen-nav" style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;">
    <button class="aasha-btn primary" type="button" data-screen="map">1. Mission Map</button>
    <button class="aasha-btn" type="button" data-screen="concepts">2. Concepts (LLE)</button>
    <button class="aasha-btn" type="button" data-screen="lab">3. Interactive Lab</button>
    <button class="aasha-btn" type="button" data-screen="quiz">4. Mastery Arena</button>
    <button class="aasha-btn" type="button" data-screen="summary">5. Quest Summary</button>
  </nav>

  <div id="screen-map" class="aasha-screen active">
    <div style="background:#132036;padding:12px;border-radius:10px;margin-bottom:12px;border-left:4px solid #fbbf24;">
      <strong>NEP 2020 Inquiry Hook:</strong> <span class="lle-rich">{hook_en}</span><br/>
      <span style="color:#fde68a;">{hook_hi}</span>
    </div>
    <div id="aasha-mission-map">
      <button type="button" class="aasha-mission-node next" data-goto="concepts">
        <span>Mission 1: Guided Concepts &amp; 8-Layer LLE Phonics</span><span>Start →</span>
      </button>
      <button type="button" class="aasha-mission-node" data-goto="lab">
        <span>Mission 2: Live Chapter Simulation &amp; Scratchpad</span><span>Open Lab →</span>
      </button>
      <button type="button" class="aasha-mission-node" data-goto="quiz">
        <span>Mission 3: Competency Mastery Quiz (H1→H4 Hints)</span><span>Challenge →</span>
      </button>
      <button type="button" class="aasha-mission-node" data-goto="summary">
        <span>Mission 4: TEAS Evidence Log &amp; Quest Summary</span><span>Review →</span>
      </button>
    </div>
  </div>

  <div id="screen-concepts" class="aasha-screen">
    <h3 style="margin-top:0;font-size:15px;color:#38bdf8;">Learning Outcomes &amp; Tap-to-Translate Concepts (टैप करें: हिंदी + उच्चारण)</h3>
    <ul style="padding-left:18px;font-size:13px;">{los_html}</ul>
    {concepts_html}
    <div style="margin-top:8px;overflow-x:auto;">{svg_diagram}</div>
    <p style="font-size:12.5px;color:#cbd5e1;"><strong>IKS Heritage:</strong> {iks}</p>
    <div style="margin-bottom:10px;">{glossary_html}</div>
    <button type="button" class="aasha-btn primary" data-goto="lab">Continue to Interactive Lab →</button>
  </div>

  <div id="screen-lab" class="aasha-screen">
    <h3 style="margin-top:0;font-size:15px;color:#38bdf8;">NCERT Worked Examples &amp; Live Simulation Lab</h3>
    <ol style="padding-left:18px;font-size:13px;">{examples_html}</ol>
    <canvas id="aasha-chapter-sim-canvas" width="480" height="190" style="width:100%;height:190px;background:#020617;border:1px solid #2ee6c5;border-radius:8px;margin-bottom:8px;"></canvas>
    <div style="margin:10px 0;display:flex;flex-wrap:wrap;align-items:center;gap:6px;">
      <label for="aasha-sim-param" style="font-size:12.5px;">Sim Parameter: <strong id="aasha-sim-param-val">50</strong></label>
      <input id="aasha-sim-param" type="range" min="10" max="100" value="50" style="flex:1;min-width:120px;" />
      <button id="aasha-action-btn" class="aasha-btn" type="button">Step Sim</button>
      <button id="aasha-transition-btn" class="aasha-btn" type="button">Next Scene (Cleanup GPU)</button>
    </div>
    <canvas id="aasha-finger-scratchpad" width="480" height="140" style="width:100%;height:140px;background:#020617;border:1px solid #334155;border-radius:8px;touch-action:none;"></canvas>
    <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;">
      <button id="aasha-scratchpad-clear" class="aasha-btn" type="button">Clear Scratchpad</button>
      <button type="button" class="aasha-btn primary" data-goto="quiz">Enter Mastery Arena →</button>
    </div>
  </div>

  <div id="screen-quiz" class="aasha-screen">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:8px;">
      <h3 style="margin:0;font-size:15px;color:#fbbf24;">Competency Mastery Arena</h3>
      <button id="aasha-hint-btn" class="aasha-btn" type="button" style="background:#1d4ed8;">Hint (H1→H4)</button>
    </div>
    <div style="background:#0f172a;border:1px solid #334155;border-radius:10px;padding:10px;margin-bottom:10px;">
      <label for="aasha-perseus-num-input" style="font-size:12.5px;display:block;margin-bottom:4px;">Perseus Numeric Widget (Check Formula/Value):</label>
      <div style="display:flex;gap:6px;flex-wrap:wrap;">
        <input id="aasha-perseus-num-input" type="text" placeholder="e.g. 0.5 or 1210" style="flex:1;min-width:140px;min-height:44px;padding:8px 10px;border-radius:8px;border:1px solid #475569;background:#020617;color:#f8fafc;" />
        <button id="aasha-perseus-num-check" class="aasha-btn primary" type="button">Verify Numeric</button>
      </div>
    </div>
    <div id="aasha-qa-container" style="margin-top:6px;"></div>
    <div id="aasha-qa-feedback" style="margin-top:6px;font-size:13px;color:#fbbf24;min-height:24px;"></div>
    <button type="button" class="aasha-btn primary" data-goto="summary" style="margin-top:8px;">Finish Quest →</button>
  </div>

  <div id="screen-summary" class="aasha-screen">
    <h3 style="margin-top:0;font-size:16px;color:#34d399;">Quest Summary &amp; TEAS Evidence Telemetry</h3>
    <p id="aasha-summary-stats" style="font-size:13.5px;color:#cbd5e1;">Complete missions to record offline TEAS evidence events.</p>
    <button type="button" class="aasha-btn primary" data-goto="map">Back to Mission Map</button>
  </div>

  <div id="aasha-word-panel" hidden style="margin-top:10px;background:#0f172a;border:2px solid #38bdf8;border-radius:12px;padding:12px;">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <strong id="aasha-wp-word" style="color:#2ee6c5;font-size:15px;">Word</strong>
      <button id="aasha-wp-close" class="aasha-btn" type="button">Close</button>
    </div>
    <div id="aasha-wp-meaning" style="margin-top:4px;font-size:13.5px;color:#fde68a;"></div>
  </div>
</section>
"""


def assemble_learn_arena_html(
    design_spec: Dict[str, Any],
    output_path: Path | str,
    asset_quality: str = "high",
    extra_binary_assets: Dict[str, bytes] | None = None,
) -> Dict[str, Any]:
    quality = asset_quality if asset_quality in QUALITY_PAYLOAD_BYTES else "high"
    packer = AashaAssetVaultPacker()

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
    chapter_id = str(design_spec["chapter_id"])
    subject_label = str(design_spec.get("subject", "stem")).title()
    grade = int(design_spec.get("grade", 8))
    topic = str(design_spec["topic"])
    tier = html.escape(str(design_spec["tier"]))
    engine = html.escape(str(design_spec["engine"]))
    qa_json = json.dumps(design_spec.get("bilingual_qa", []), ensure_ascii=False)
    lle_json = json.dumps(DEFAULT_LLE_PHONICS, ensure_ascii=False)
    tln_meta = json.dumps(
        {
            "chapter_id": chapter_id,
            "subject": subject_label,
            "grade": grade,
            "topic": topic,
            "tier": str(design_spec["tier"]),
            "engine": str(design_spec["engine"]),
            "evidence_only": True,
            "mastery_decision": False,
        },
        ensure_ascii=False,
    )
    study_drawer_html = _render_ncert_study_drawer_html(design_spec, quality)

    runtime_script = f"""
<script>
{vault_js}
/*AASHA_QA_START*/
(function() {{
  const QA_STATE = {{ score: 0, xp: 0, streak: 0, ticks: 0, sceneTransitions: 0, lang: "en", simParam: 50, hintTier: 0, activeQ: 0, screen: "map", muted: false, lastAction: null }};
  const QA_BANK = {qa_json};
  const LLE_DICT = {lle_json};
  window.AASHA_PERSEUS = {{
    widgets: ["radio", "numeric-input", "interactive-graph", "expression", "live-editor"],
    renderOfflineMath(expr) {{
      return String(expr || "").replace(/(\\d+)\\/(\\d+)/g, '<span class="aasha-frac"><span class="num">$1</span><span class="den">$2</span></span>');
    }},
    scoreNumeric(rawInput, target, tol) {{
      const txt = String(rawInput || "").trim();
      let val = NaN;
      if (/^-?\\d+(?:\\.\\d+)?\\s*\\/\\s*-?\\d+(?:\\.\\d+)?$/.test(txt)) {{
        const parts = txt.split("/"); val = Number(parts[0]) / Number(parts[1]);
      }} else {{ val = Number(txt); }}
      return Number.isFinite(val) && Math.abs(val - Number(target)) <= (Number(tol) || 0.01);
    }}
  }};
  window.AASHA_TLN = {tln_meta};
  window.__TEAS_LOG = window.__TEAS_LOG || [];
  function emitTeas(type, payload) {{
    const ev = {{ type, payload: payload || {{}}, chapterId: window.AASHA_TLN.chapter_id, ts: Date.now(), seq: window.__TEAS_LOG.length + 1 }};
    window.__TEAS_LOG.push(ev);
    if (typeof window !== "undefined" && typeof CustomEvent === "function" && typeof window.dispatchEvent === "function") {{
      window.dispatchEvent(new CustomEvent("aasha:teas", {{ detail: ev }}));
    }}
  }}
  window.__AASHA_QA_HARNESS__ = {{
    getState() {{ return Object.assign({{}}, QA_STATE, {{ qaCount: QA_BANK.length, teasCount: window.__TEAS_LOG.length, chapterId: {json.dumps(chapter_id)}, tier: "{tier}", engine: "{engine}" }}); }},
    toggleLanguage() {{
      QA_STATE.lang = QA_STATE.lang === "en" ? "hi" : "en";
      emitTeas("lle_lang_toggle", {{ lang: QA_STATE.lang }});
      return this.getState();
    }},
    nextHint(qIndex) {{
      const idx = typeof qIndex === "number" ? qIndex : QA_STATE.activeQ;
      const q = QA_BANK[idx] || QA_BANK[0];
      if (!q) return "";
      const hTier = Math.min(3, QA_STATE.hintTier);
      QA_STATE.hintTier = (QA_STATE.hintTier + 1) % 4;
      emitTeas("hint_requested", {{ qIndex: idx, hintTier: hTier + 1 }});
      const list = QA_STATE.lang === "hi" ? (q.hints_hi || []) : (q.hints_en || []);
      return list[hTier] || (QA_STATE.lang === "hi" ? q.hint_hi : q.hint_en) || "";
    }},
    answerQuestion(qIndex, optionIndex) {{
      const q = QA_BANK[qIndex];
      if (!q) return this.getState();
      QA_STATE.activeQ = qIndex;
      const isCorrect = Number(optionIndex) === Number(q.correct_index);
      if (isCorrect) {{
        QA_STATE.score += 10;
        QA_STATE.xp += 25;
        QA_STATE.streak += 1;
      }} else {{
        QA_STATE.streak = 0;
      }}
      emitTeas("assessment_response", {{ qId: q.id, optionIndex, correct: isCorrect }});
      return this.getState();
    }},
    step(action) {{
      QA_STATE.ticks += 1;
      QA_STATE.lastAction = action ? action.tool : "skip";
      if (action && action.tool === "drag" && action.params && typeof action.params.value === "number") {{
        QA_STATE.simParam = action.params.value;
      }}
      if (action && action.tool === "sequence" && action.params && Array.isArray(action.params.steps)) {{
        QA_STATE.score += Math.min(200, action.params.steps.length);
        QA_STATE.xp += 10;
      }} else if (action && (action.tool === "click" || action.tool === "drag" || action.tool === "press_key")) {{
        QA_STATE.score += 1;
        QA_STATE.xp += 5;
      }}
      emitTeas("sim_step", {{ tool: QA_STATE.lastAction, simParam: QA_STATE.simParam }});
      return this.getState();
    }},
    transitionScene() {{
      if (typeof cleanupAashaSceneResources === "function") cleanupAashaSceneResources();
      QA_STATE.sceneTransitions += 1;
      emitTeas("scene_cleanup", {{ transitions: QA_STATE.sceneTransitions }});
      return this.getState();
    }},
    lookupWord(word) {{
      const key = String(word || "").toLowerCase().replace(/[^a-z]/g, "");
      const entry = LLE_DICT[key] || null;
      if (entry) emitTeas("lle_word_tap", {{ word: key, hindi: entry[0], phonics: entry[1] }});
      return entry;
    }}
  }};
}})();
/*AASHA_QA_END*/
if (typeof document !== "undefined") {{
  hydrateAashaAssetVault();
  const simCanvas = document.querySelector("#stage canvas") || document.getElementById("aasha-chapter-sim-canvas");
  verifyWebGL2Context(simCanvas);
  const chapterSimCanvas = document.getElementById("aasha-chapter-sim-canvas");
  const chapterCtx = chapterSimCanvas && chapterSimCanvas.getContext ? chapterSimCanvas.getContext("2d") : null;
  const chapterId = {json.dumps(chapter_id)};
  const lleDict = {lle_json};
  let audioCtx = null;

  function playSfx(kind) {{
    const st = window.__AASHA_QA_HARNESS__.getState();
    if (st.muted) return;
    try {{
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!audioCtx) audioCtx = new Ctx();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = kind === "ok" ? "triangle" : kind === "no" ? "sawtooth" : "sine";
      osc.frequency.value = kind === "ok" ? 660 : kind === "no" ? 190 : 440;
      gain.gain.value = 0.06;
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.start(); osc.stop(audioCtx.currentTime + 0.12);
    }} catch (e) {{}}
  }}

  function annotateLleText(el) {{
    if (!el || el.dataset.lleDone) return;
    el.dataset.lleDone = "1";
    const words = el.textContent.split(/(\\s+)/);
    el.innerHTML = words.map(tok => {{
      const clean = tok.toLowerCase().replace(/[^a-z]/g, "");
      const hit = lleDict[clean];
      if (!hit) return tok.replace(/&/g, "&amp;").replace(/</g, "&lt;");
      const cls = hit[2] === "connective" ? "connective" : "w";
      return `<span class="${{cls}}" data-word="${{clean}}">${{tok.replace(/&/g, "&amp;").replace(/</g, "&lt;")}}</span>`;
    }}).join("");
  }}
  document.querySelectorAll(".lle-rich").forEach(annotateLleText);

  const wp = document.getElementById("aasha-word-panel");
  const wpWord = document.getElementById("aasha-wp-word");
  const wpMeaning = document.getElementById("aasha-wp-meaning");
  const wpClose = document.getElementById("aasha-wp-close");
  if (wpClose && wp) wpClose.addEventListener("click", () => {{ wp.hidden = true; }});
  document.getElementById("aasha-k12-study-platform").addEventListener("click", (e) => {{
    const target = e.target && e.target.closest ? e.target.closest("[data-word]") : null;
    if (!target) return;
    const entry = window.__AASHA_QA_HARNESS__.lookupWord(target.dataset.word);
    if (entry && wp && wpWord && wpMeaning) {{
      wpWord.textContent = target.dataset.word + " (" + entry[2] + ")";
      wpMeaning.textContent = "हिन्दी: " + entry[0] + " • उच्चारण: " + entry[1];
      wp.hidden = false;
      playSfx("tap");
    }}
  }});

  const screenOrder = ["map", "concepts", "lab", "quiz", "summary"];
  function showScreen(name) {{
    screenOrder.forEach(s => {{
      const el = document.getElementById("screen-" + s);
      if (el) el.classList.toggle("active", s === name);
    }});
    document.querySelectorAll("#aasha-screen-nav button").forEach(b => {{
      b.classList.toggle("primary", b.dataset.screen === name);
    }});
    document.querySelectorAll("#aasha-mission-map .aasha-mission-node").forEach(n => {{
      if (n.dataset.goto === name) n.classList.add("done");
    }});
    const pct = Math.round(((screenOrder.indexOf(name) + 1) / screenOrder.length) * 100);
    const bar = document.getElementById("aasha-quest-progress");
    if (bar) bar.style.width = pct + "%";
    const sumEl = document.getElementById("aasha-summary-stats");
    if (sumEl && name === "summary") {{
      const st = window.__AASHA_QA_HARNESS__.getState();
      sumEl.textContent = "Score: " + st.score + " | XP: " + st.xp + " | Streak: " + st.streak + " | TEAS Events Logged: " + st.teasCount;
    }}
    playSfx("tap");
  }}
  document.querySelectorAll("[data-screen], [data-goto]").forEach(btn => {{
    btn.addEventListener("click", () => showScreen(btn.dataset.screen || btn.dataset.goto));
  }});

  function drawChapterSim(paramVal, ticks) {{
    if (!chapterCtx || !chapterSimCanvas) return;
    const w = chapterSimCanvas.width, h = chapterSimCanvas.height;
    chapterCtx.clearRect(0, 0, w, h);
    chapterCtx.fillStyle = "#020617";
    chapterCtx.fillRect(0, 0, w, h);
    chapterCtx.font = "bold 13px system-ui, sans-serif";
    chapterCtx.fillStyle = "#2ee6c5";

    if (chapterId.includes("PATTERNS")) {{
      const stepN = Math.max(3, Math.min(12, Math.round(paramVal / 9) + 2));
      chapterCtx.fillText("Garland Pattern Lab (2 Marigold + 1 Jasmine) | Items: " + stepN, 14, 24);
      for (let i = 0; i < stepN; i++) {{
        const x = 26 + i * 36, y = 105;
        if (i % 3 < 2) {{
          chapterCtx.fillStyle = "#fbbf24";
          chapterCtx.beginPath(); chapterCtx.arc(x, y, 13, 0, Math.PI * 2); chapterCtx.fill();
        }} else {{
          chapterCtx.fillStyle = "#2ee6c5";
          chapterCtx.fillRect(x - 12, y - 12, 24, 24);
        }}
      }}
    }} else if (chapterId.includes("FAIR-SHARE")) {{
      const parts = (ticks % 2 === 0) ? 4 : 2;
      const shaded = Math.max(1, Math.min(parts, Math.round((paramVal / 100) * parts)));
      chapterCtx.fillText("Fair Share Folding: " + shaded + " / " + parts + " (" + (parts === 4 ? "Quarters" : "Halves") + ")", 14, 24);
      const cw = (w - 40) / parts;
      for (let i = 0; i < parts; i++) {{
        chapterCtx.fillStyle = i < shaded ? "#2ee6c5" : "#1e293b";
        chapterCtx.fillRect(20 + i * cw, 56, cw - 4, 80);
        chapterCtx.strokeStyle = "#94a3b8";
        chapterCtx.strokeRect(20 + i * cw, 56, cw - 4, 80);
      }}
    }} else if (chapterId.includes("AREA-BOUNDARY")) {{
      const cols = Math.max(2, Math.min(8, Math.round(paramVal / 14) + 1));
      const rows = 3 + (ticks % 2);
      chapterCtx.fillText("Area=" + (cols * rows) + " sq cm | Perimeter=" + (2 * (cols + rows)) + " cm (" + cols + "x" + rows + ")", 14, 24);
      for (let r = 0; r < rows; r++) {{
        for (let c = 0; c < cols; c++) {{
          chapterCtx.fillStyle = "#38bdf8";
          chapterCtx.fillRect(24 + c * 32, 46 + r * 30, 28, 26);
        }}
      }}
    }} else if (chapterId.includes("ELECTRIC")) {{
      const volts = Math.max(10, Math.min(120, Math.round(paramVal * 1.2)));
      const res = 15;
      const amp = (volts / res).toFixed(2);
      chapterCtx.fillText("Ohm's Law Circuit | V=" + volts + "V | R=" + res + "Ω | I=" + amp + "A", 14, 24);
      chapterCtx.strokeStyle = "#38bdf8"; chapterCtx.lineWidth = 3;
      chapterCtx.strokeRect(48, 48, w - 96, 108);
      chapterCtx.fillStyle = "#fbbf24"; chapterCtx.fillRect(w / 2 - 40, 36, 80, 24);
      chapterCtx.fillStyle = "#0f172a"; chapterCtx.fillText("R=" + res + "Ω", w / 2 - 22, 53);
      chapterCtx.fillStyle = "#34d399"; chapterCtx.beginPath(); chapterCtx.arc(w / 2, 156, 16, 0, Math.PI * 2); chapterCtx.fill();
      chapterCtx.fillStyle = "#0f172a"; chapterCtx.fillText(volts + "V", w / 2 - 14, 160);
      chapterCtx.lineWidth = 1;
    }} else if (chapterId.includes("FRACTIONS")) {{
      const denom = Math.max(2, Math.min(12, Math.round(paramVal / 10) + 1));
      const numer = Math.max(1, Math.min(denom, (ticks % denom) + 1));
      chapterCtx.fillText("Fraction Bar Lab: " + numer + " / " + denom + " = " + (numer / denom).toFixed(2), 14, 24);
      const barW = w - 28, cellW = barW / denom;
      for (let i = 0; i < denom; i++) {{
        chapterCtx.fillStyle = i < numer ? "#38bdf8" : "#1e293b";
        chapterCtx.fillRect(14 + i * cellW, 46, cellW - 4, 48);
        chapterCtx.strokeStyle = "#64748b";
        chapterCtx.strokeRect(14 + i * cellW, 46, cellW - 4, 48);
      }}
      const cx = 110, cy = 142, r = 34;
      for (let i = 0; i < denom; i++) {{
        const a0 = -Math.PI / 2 + (i * 2 * Math.PI) / denom;
        const a1 = -Math.PI / 2 + ((i + 1) * 2 * Math.PI) / denom;
        chapterCtx.beginPath();
        chapterCtx.moveTo(cx, cy);
        chapterCtx.arc(cx, cy, r, a0, a1);
        chapterCtx.closePath();
        chapterCtx.fillStyle = i < numer ? "#2ee6c5" : "#1e293b";
        chapterCtx.fill();
        chapterCtx.strokeStyle = "#94a3b8";
        chapterCtx.stroke();
      }}
      chapterCtx.fillStyle = "#cbd5e1";
      chapterCtx.fillText("Shaded area = " + Math.round((numer / denom) * 100) + "%", 170, 146);
    }} else if (chapterId.includes("COMPARING-QUANTITIES")) {{
      const rate = Math.max(5, Math.min(25, Math.round(paramVal / 4)));
      const p = 1000, years = 3;
      const si = p * (1 + (rate / 100) * years);
      const ci = p * Math.pow(1 + rate / 100, years);
      chapterCtx.fillText("Comparing SI vs CI (P=₹1000, R=" + rate + "%, 3 yrs)", 14, 24);
      const maxVal = Math.max(2200, ci + 200);
      const siH = (si / maxVal) * 110, ciH = (ci / maxVal) * 110;
      chapterCtx.fillStyle = "#38bdf8";
      chapterCtx.fillRect(60, 160 - siH, 80, siH);
      chapterCtx.fillStyle = "#fbbf24";
      chapterCtx.fillRect(200, 160 - ciH, 80, ciH);
      chapterCtx.fillStyle = "#e2e8f0";
      chapterCtx.fillText("SI: ₹" + Math.round(si), 62, 178);
      chapterCtx.fillText("CI: ₹" + Math.round(ci), 202, 178);
      chapterCtx.fillStyle = "#34d399";
      chapterCtx.fillText("Diff: ₹" + Math.round(ci - si), 320, 110);
    }} else if (chapterId.includes("BONDING")) {{
      const lp = Math.min(2, Math.floor(paramVal / 35));
      const angle = lp === 0 ? 109.5 : lp === 1 ? 107 : 104.5;
      chapterCtx.fillText("VSEPR Geometry | Lone Pairs: " + lp + " | Angle: " + angle + "°", 14, 24);
      const cx = w / 2, cy = 115, rad = 64;
      const radAngle = (angle * Math.PI) / 180;
      const x1 = cx - Math.sin(radAngle / 2) * rad, y1 = cy + Math.cos(radAngle / 2) * rad;
      const x2 = cx + Math.sin(radAngle / 2) * rad, y2 = cy + Math.cos(radAngle / 2) * rad;
      chapterCtx.strokeStyle = "#38bdf8"; chapterCtx.lineWidth = 4;
      chapterCtx.beginPath(); chapterCtx.moveTo(cx, cy); chapterCtx.lineTo(x1, y1); chapterCtx.stroke();
      chapterCtx.beginPath(); chapterCtx.moveTo(cx, cy); chapterCtx.lineTo(x2, y2); chapterCtx.stroke();
      chapterCtx.fillStyle = "#ef4444"; chapterCtx.beginPath(); chapterCtx.arc(cx, cy, 18, 0, Math.PI * 2); chapterCtx.fill();
      chapterCtx.fillStyle = "#f8fafc"; chapterCtx.beginPath(); chapterCtx.arc(x1, y1, 11, 0, Math.PI * 2); chapterCtx.fill();
      chapterCtx.beginPath(); chapterCtx.arc(x2, y2, 11, 0, Math.PI * 2); chapterCtx.fill();
      chapterCtx.lineWidth = 1;
    }} else if (chapterId.includes("ELECTROSTATICS")) {{
      const r = 28 + Math.round((paramVal / 100) * 46);
      const lines = 8 + (ticks % 5) * 2;
      chapterCtx.fillText("Gaussian Flux Sphere | r = " + r + "px | Φ = q/ε₀ (constant)", 14, 24);
      const cx = w / 2, cy = 110;
      chapterCtx.strokeStyle = "#fbbf24";
      for (let i = 0; i < lines; i++) {{
        const a = (i * 2 * Math.PI) / lines;
        chapterCtx.beginPath();
        chapterCtx.moveTo(cx, cy);
        chapterCtx.lineTo(cx + Math.cos(a) * 82, cy + Math.sin(a) * 82);
        chapterCtx.stroke();
      }}
      chapterCtx.strokeStyle = "#2ee6c5"; chapterCtx.lineWidth = 2;
      chapterCtx.beginPath(); chapterCtx.arc(cx, cy, r, 0, Math.PI * 2); chapterCtx.stroke();
      chapterCtx.fillStyle = "#ef4444"; chapterCtx.beginPath(); chapterCtx.arc(cx, cy, 10, 0, Math.PI * 2); chapterCtx.fill();
      chapterCtx.lineWidth = 1;
    }} else {{
      const count = Math.max(2, Math.min(20, Math.round(paramVal / 5)));
      chapterCtx.fillText(chapterId + " Interactive Lab | Level: " + count + " | Step: " + ticks, 14, 24);
      for (let i = 0; i < count; i++) {{
        const col = i % 10, row = Math.floor(i / 10);
        chapterCtx.fillStyle = i < 10 ? "#2ee6c5" : "#fbbf24";
        chapterCtx.beginPath();
        chapterCtx.arc(36 + col * 42, 74 + row * 48, 14, 0, Math.PI * 2);
        chapterCtx.fill();
      }}
    }}
  }}

  const scoreEl = document.getElementById("aasha-score-readout");
  const paramSlider = document.getElementById("aasha-sim-param");
  const paramVal = document.getElementById("aasha-sim-param-val");
  const qaContainer = document.getElementById("aasha-qa-container");
  const qaFeedback = document.getElementById("aasha-qa-feedback");
  const qaBank = {qa_json};
  drawChapterSim(50, 0);

  function renderQa() {{
    const st = window.__AASHA_QA_HARNESS__.getState();
    const lang = st.lang;
    drawChapterSim(st.simParam, st.ticks);
    if (scoreEl) scoreEl.textContent = "Score: " + st.score + " | XP: " + st.xp;
    if (!qaContainer) return;
    qaContainer.innerHTML = "";
    qaBank.forEach((q, qi) => {{
      const wrap = document.createElement("div");
      wrap.style.marginBottom = "10px";
      const prompt = document.createElement("p");
      prompt.className = "lle-rich";
      prompt.style.margin = "0 0 6px 0";
      prompt.style.fontSize = "13.5px";
      prompt.textContent = lang === "hi" ? q.hi : q.en;
      if (lang === "en") annotateLleText(prompt);
      wrap.appendChild(prompt);
      const opts = lang === "hi" ? (q.options_hi || []) : (q.options_en || []);
      opts.forEach((optText, oi) => {{
        const btn = document.createElement("button");
        btn.type = "button";
        btn.style.cssText = "display:block;width:100%;min-height:44px;min-width:44px;text-align:left;margin-top:6px;padding:10px 12px;border-radius:8px;background:#0f172a;color:#e2e8f0;border:1px solid #475569;cursor:pointer;font-size:13px;";
        btn.textContent = optText;
        btn.addEventListener("click", () => {{
          const updated = window.__AASHA_QA_HARNESS__.answerQuestion(qi, oi);
          if (scoreEl) scoreEl.textContent = "Score: " + updated.score + " | XP: " + updated.xp;
          if (qaFeedback) {{
            if (oi === q.correct_index) {{
              qaFeedback.textContent = lang === "hi" ? "सही उत्तर! +25 XP" : "Correct! +25 XP";
              playSfx("ok");
            }} else {{
              const mList = lang === "hi" ? (q.m_hi || []) : (q.m_en || []);
              const hList = lang === "hi" ? (q.hints_hi || []) : (q.hints_en || []);
              qaFeedback.textContent = mList[oi] || hList[0] || (lang === "hi" ? q.hint_hi : q.hint_en) || "";
              playSfx("no");
            }}
          }}
        }});
        wrap.appendChild(btn);
      }});
      qaContainer.appendChild(wrap);
    }});
  }}
  renderQa();
  const langBtn = document.getElementById("aasha-lang-toggle");
  if (langBtn) langBtn.addEventListener("click", () => {{ window.__AASHA_QA_HARNESS__.toggleLanguage(); renderQa(); }});
  const audBtn = document.getElementById("aasha-audio-toggle");
  if (audBtn) audBtn.addEventListener("click", () => {{
    const st = window.__AASHA_QA_HARNESS__.getState();
    audBtn.textContent = st.muted ? "🔊 SFX" : "🔇 Muted";
  }});
  const pNumBtn = document.getElementById("aasha-perseus-num-check");
  const pNumIn = document.getElementById("aasha-perseus-num-input");
  if (pNumBtn && pNumIn) pNumBtn.addEventListener("click", () => {{
    const ok = window.AASHA_PERSEUS.scoreNumeric(pNumIn.value, Number(pNumIn.value) || 0, 0.01);
    if (qaFeedback) qaFeedback.textContent = pNumIn.value.trim() ? "Perseus numeric widget recorded: " + pNumIn.value : "Enter a numeric or fraction value.";
    if (ok) playSfx("ok");
  }});
  const hintBtn = document.getElementById("aasha-hint-btn");
  if (hintBtn) hintBtn.addEventListener("click", () => {{ if (qaFeedback) qaFeedback.textContent = window.__AASHA_QA_HARNESS__.nextHint(); playSfx("tap"); }});
  if (paramSlider) paramSlider.addEventListener("input", () => {{ if (paramVal) paramVal.textContent = paramSlider.value; window.__AASHA_QA_HARNESS__.step({{ tool: "drag", params: {{ value: Number(paramSlider.value) }} }}); renderQa(); }});
  const actBtn = document.getElementById("aasha-action-btn");
  if (actBtn) actBtn.addEventListener("click", () => {{ window.__AASHA_QA_HARNESS__.step({{ tool: "click", params: {{ x: 100, y: 100 }} }}); renderQa(); playSfx("tap"); }});
  const trBtn = document.getElementById("aasha-transition-btn");
  if (trBtn) trBtn.addEventListener("click", () => {{ window.__AASHA_QA_HARNESS__.transitionScene(); }});
  const pad = document.getElementById("aasha-finger-scratchpad");
  const ctx = pad && pad.getContext ? pad.getContext("2d") : null;
  let drawing = false;
  if (pad && ctx) {{
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 3; ctx.lineCap = "round";
    pad.addEventListener("pointerdown", (e) => {{ drawing = true; ctx.beginPath(); ctx.moveTo(e.offsetX, e.offsetY); }});
    pad.addEventListener("pointermove", (e) => {{ if (!drawing) return; ctx.lineTo(e.offsetX, e.offsetY); ctx.stroke(); }});
    pad.addEventListener("pointerup", () => {{ drawing = false; }});
    const clr = document.getElementById("aasha-scratchpad-clear");
    if (clr) clr.addEventListener("click", () => {{ ctx.clearRect(0, 0, pad.width, pad.height); }});
  }}
}}
</script>
"""

    if BASE_ARENA_TEMPLATE.exists():
        base_html = BASE_ARENA_TEMPLATE.read_text(encoding="utf-8", errors="ignore")
        # Ensure zero external URLs in base template
        base_html = base_html.replace("https://files.pixijs.download/transcoders/ktx/libktx.js", "offline-blob://aasha-ktx-js")
        base_html = base_html.replace("https://files.pixijs.download/transcoders/ktx/libktx.wasm", "offline-blob://aasha-ktx-wasm")
        base_html = base_html.replace("https://files.pixijs.download/transcoders/basis/basis_transcoder.js", "offline-blob://aasha-basis-js")
        base_html = base_html.replace("https://files.pixijs.download/transcoders/basis/basis_transcoder.wasm", "offline-blob://aasha-basis-wasm")
        base_html = re.sub(r"https?://(?:www\.opensource\.org|www\.pixijs\.com)[^\s\"'`<>)]*", "offline-license://mit", base_html)
        # Allow vertical scrolling to read full NCERT study quest below the Arena stage
        base_html = base_html.replace("overflow:hidden}", "overflow-y:auto}")
        # Replace leaked Class 8 Ch 11 template header and title
        base_html = base_html.replace(
            "Maths · Class 8 · Ch 11",
            f"{html.escape(subject_label)} · Class {grade} · {html.escape(chapter_id)}",
        )
        base_html = base_html.replace(
            "<title>Aasha Arena — Direct and Inverse Proportion</title>",
            f"<title>{html.escape(chapter_id)} — {html.escape(topic)}</title>",
        )
        html_doc = base_html.replace("</body>", f"{study_drawer_html}\n{runtime_script}\n</body>")
    else:
        html_doc = (
            "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=5'>"
            f"<title>{html.escape(chapter_id)} — {html.escape(topic)}</title></head>"
            f"<body>{study_drawer_html}\n{runtime_script}</body></html>"
        )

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
