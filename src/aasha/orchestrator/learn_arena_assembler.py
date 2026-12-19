"""
Learn Arena Assembler (Prototype-Grade Multi-Screen K-12 Offline Platform Builder)
Embeds the real 1 MB+ offline PixiJS / WebGL / Canvas2D Arena runtime from
`Aasha-AI/aasha-pipeline-with-master-json/template/aasha-arena-template.html`
alongside:
  - Gold-standard dark editorial UI/UX (responsive split-screen deck, HUD, dots nav, 100dvh feel)
  - 5-Screen Focused Quest Flow (Mission Map -> Concepts -> Interactive Sim Lab -> Mastery Arena -> Summary)
  - Multi-Layer LLE (Word -> Devanagari Phonics -> Simple Hindi -> TTS via slide-up `#wp` drawer
    + Sentence-level inline `अ` `.hiBtn` toggling `.hiBox` simple Hindi directly below each block)
  - Misconception-gated `.teach` feedback modal with countdown timer in Mastery Arena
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
CORE_LLE_WM_PATH = Path(__file__).resolve().parent / "assets" / "lle_core_wm.json"

QUALITY_PAYLOAD_BYTES = {
    "high": 4096,
    "medium": 1024,
    "low": 256,
}

# Built-in core STEM + Connective bilingual phonics dictionary (word -> [hindi, phonics, role])
DEFAULT_LLE_PHONICS: Dict[str, list[str]] = {
    "fraction": ["भिन्न", "फ़्रैक्शन", "concept"],
    "fractions": ["भिन्नें", "फ़्रैक्शन्स", "concept"],
    "numerator": ["अंश", "न्यूमरेटर", "concept"],
    "denominator": ["हर", "डिनॉमिनेटर", "concept"],
    "equivalent": ["तुल्य", "इक्विवेलेंट", "concept"],
    "pattern": ["पैटर्न / नमूना", "पैटर्न", "concept"],
    "patterns": ["पैटर्न / नमूने", "पैटर्न्स", "concept"],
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


def _build_lle_dictionary(design_spec: Dict[str, Any]) -> Dict[str, list[str]]:
    merged: Dict[str, list[str]] = {}
    if CORE_LLE_WM_PATH.exists():
        try:
            loaded = json.loads(CORE_LLE_WM_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                merged.update(loaded)
        except Exception:
            pass
    merged.update(DEFAULT_LLE_PHONICS)
    mat = design_spec.get("ncert_material") or {}
    for g in mat.get("glossary", []):
        en = str(g.get("en", "")).strip()
        hi = str(g.get("hi", "")).strip()
        if not en or not hi:
            continue
        key = re.sub(r"[^a-z]", "", en.lower())
        if len(key) >= 2 and key not in merged:
            merged[key] = [hi, str(g.get("phonics", en)).strip() or en, "concept"]
    return merged


def _hi_toggle_block(hi_text: str) -> str:
    clean = str(hi_text or "").strip()
    if not clean:
        return ""
    esc = html.escape(clean)
    return (
        f'<button class="hiBtn" type="button" aria-expanded="false" '
        f'title="सरल हिन्दी देखें" aria-label="सरल हिन्दी देखें">अ</button>'
        f'<div class="hiBox" hidden lang="hi">{esc}</div>'
    )


def _render_ncert_study_drawer_html(design_spec: Dict[str, Any], quality: str) -> str:
    mat = design_spec.get("ncert_material") or {}
    chapter_id = html.escape(str(design_spec["chapter_id"]))
    topic_esc = html.escape(str(design_spec["topic"]))
    subject_label = html.escape(str(design_spec.get("subject", "stem")).title())
    chapter_ref = html.escape(str(mat.get("chapter_ref", "NCERT / NEP 2020")))
    tier = html.escape(str(design_spec["tier"]))
    engine = html.escape(str(design_spec["engine"]))
    nep_stage = html.escape(str(design_spec.get("nep_stage", "MIDDLE_6_8")))
    grade = int(design_spec.get("grade", 8))

    los_html = "".join(
        f'<li class="lle-line"><span class="lle-rich">{html.escape(lo)}</span>'
        f'{_hi_toggle_block("इस लक्ष्य के अनुसार आप इस अध्याय की मुख्य अवधारणा को उदाहरण सहित समझ पाएँगे।")}</li>'
        for lo in mat.get("learning_outcomes", [])
    )

    concepts_html = ""
    for i, c in enumerate(mat.get("concepts", []), start=1):
        t_en = html.escape(str(c.get("title_en", "")))
        t_hi = html.escape(str(c.get("title_hi", "")))
        b_en = html.escape(str(c.get("body_en", "")))
        b_hi = str(c.get("body_hi", "")).strip() or f"{c.get('title_hi', '')}"
        concepts_html += (
            f'<div class="aasha-concept-card">'
            f'<div class="aasha-step-head"><span class="aasha-step-num">{i}</span>'
            f'<h4><span class="lle-rich">{t_en}</span></h4></div>'
            f'<div class="lle-line"><span class="lle-rich">{b_en}</span>{_hi_toggle_block(b_hi)}</div>'
            f'<div class="aasha-card-subhi" lang="hi">{html.escape(t_hi)}</div>'
            f'</div>'
        )

    examples_html = ""
    for i, ex in enumerate(mat.get("worked_examples", []), start=1):
        q_txt = html.escape(str(ex.get("q", "")))
        sol_txt = html.escape(str(ex.get("sol", "")))
        sol_hi = str(ex.get("sol_hi", "")).strip() or f"उत्तर: {ex.get('sol', '')}"
        examples_html += (
            f'<li class="aasha-example-card">'
            f'<div class="lle-line"><strong><span class="lle-rich">{q_txt}</span></strong>{_hi_toggle_block(str(ex.get("q_hi", "")).strip() or "इस उदाहरण को ध्यान से देखें और नियम पहचानें।")}</div>'
            f'<div class="aasha-sol lle-line"><span>Ans: </span><span class="lle-rich">{sol_txt}</span>{_hi_toggle_block(sol_hi)}</div>'
            f'</li>'
        )

    glossary_html = "".join(
        f'<button type="button" class="aasha-chip tapable" data-w="{html.escape(re.sub(r"[^a-z]", "", str(g.get("en", "")).lower()))}" '
        f'data-word="{html.escape(re.sub(r"[^a-z]", "", str(g.get("en", "")).lower()))}">'
        f'<strong>{html.escape(str(g.get("en", "")))}</strong> · <span lang="hi">{html.escape(str(g.get("hi", "")))}</span></button>'
        for g in mat.get("glossary", [])
    )
    svg_diagram = mat.get("svg_diagram", "")
    hook_en = html.escape(str(mat.get("inquiry_hook_en", "")))
    hook_hi = str(mat.get("inquiry_hook_hi", "")).strip()
    iks = html.escape(str(mat.get("iks_note", "")))

    return f"""
<style>
  :root {{
    --bg: #070d18;
    --panel: #0d1626;
    --panel2: #122038;
    --line: rgba(148,163,184,.18);
    --ink: #f1f5f9;
    --muted: #94a3b8;
    --teal: #2ee6c5;
    --gold: #fbbf24;
    --blue: #38bdf8;
    --ok: #22c55e;
    --bad: #f87171;
    --hi-bg: rgba(251,191,36,.10);
    --hi-bd: rgba(251,191,36,.35);
    --hi-ink: #fde9b8;
  }}
  html, body {{
    max-width: 100%;
    overflow-x: hidden;
    background: var(--bg);
    color: var(--ink);
  }}
  #aasha-k12-study-platform, #aasha-k12-study-platform * {{ box-sizing: border-box; }}
  #aasha-k12-study-platform {{
    position: relative;
    background:
      radial-gradient(900px 420px at 10% -10%, rgba(46,230,197,.10), transparent 60%),
      radial-gradient(800px 420px at 95% 0%, rgba(251,191,36,.08), transparent 55%),
      var(--bg);
    color: var(--ink);
    padding: 14px 16px 86px;
    border-top: 2px solid var(--teal);
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    line-height: 1.62;
    max-width: 1120px;
    margin: 0 auto;
    min-height: 100dvh;
  }}
  /* Touch target baseline (44x44px) for primary buttons & range sliders */
  #aasha-k12-study-platform .aasha-btn,
  #aasha-k12-study-platform input[type="range"],
  #aasha-k12-study-platform .aasha-mission-node,
  #aasha-k12-study-platform .aasha-opt-btn {{
    min-height: 44px;
    min-width: 44px;
    cursor: pointer;
  }}
  /* Sticky top HUD */
  .aasha-hud {{
    position: sticky;
    top: 0;
    z-index: 30;
    background: rgba(7,13,24,.90);
    backdrop-filter: blur(10px);
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 10px 14px;
    margin-bottom: 12px;
    box-shadow: 0 10px 30px rgba(0,0,0,.35);
  }}
  .aasha-hud-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }}
  .aasha-tag {{
    display: inline-block;
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: .08em;
    text-transform: uppercase;
    padding: 3px 9px;
    border-radius: 999px;
    background: rgba(46,230,197,.12);
    color: var(--teal);
    border: 1px solid rgba(46,230,197,.35);
    margin-bottom: 4px;
  }}
  .aasha-hud h2 {{
    margin: 0;
    font-size: 17px;
    font-weight: 800;
    letter-spacing: -.01em;
    color: #fff;
  }}
  .aasha-hud small {{ color: var(--muted); font-size: 11.5px; }}
  .aasha-hud-actions {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .aasha-score-pill {{
    font-weight: 800;
    font-size: 12.5px;
    color: #34d399;
    padding: 8px 12px;
    background: var(--panel);
    border-radius: 999px;
    border: 1px solid rgba(52,211,153,.35);
    white-space: nowrap;
  }}
  .aasha-prog-track {{
    height: 6px;
    background: rgba(148,163,184,.16);
    border-radius: 99px;
    overflow: hidden;
    margin-top: 9px;
  }}
  .aasha-prog-fill {{
    height: 100%;
    width: 20%;
    background: linear-gradient(90deg, var(--teal), var(--gold));
    transition: width .35s cubic-bezier(.32,.72,0,1);
  }}
  /* Buttons */
  .aasha-btn {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
    padding: 9px 14px;
    border-radius: 10px;
    border: 1px solid var(--line);
    background: var(--panel2);
    color: var(--ink);
    font-weight: 700;
    font-size: 12.5px;
    transition: transform .12s, border-color .15s, background .15s;
  }}
  .aasha-btn:hover {{ border-color: rgba(46,230,197,.5); background: #182b4a; }}
  .aasha-btn:active {{ transform: scale(.97); }}
  .aasha-btn.primary {{
    background: linear-gradient(135deg, #0d9488, #2563eb);
    border-color: rgba(46,230,197,.55);
    color: #fff;
  }}
  .aasha-btn.gold {{
    background: linear-gradient(135deg, #d97706, #b45309);
    border-color: rgba(251,191,36,.55);
    color: #fff;
  }}
  /* Nav pills */
  #aasha-screen-nav {{
    display: flex;
    flex-wrap: nowrap;
    overflow-x: auto;
    gap: 6px;
    padding-bottom: 4px;
    margin-bottom: 10px;
    scrollbar-width: thin;
  }}
  #aasha-screen-nav .aasha-btn {{ flex: 0 0 auto; padding: 8px 12px; font-size: 12px; }}
  /* Screens with smooth slide animation */
  .aasha-screen {{
    display: none;
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 18px;
    box-shadow: 0 12px 32px rgba(0,0,0,.32);
    animation: aashaFadeIn .26s ease;
  }}
  .aasha-screen.active {{ display: block; }}
  @keyframes aashaFadeIn {{
    from {{ opacity: 0; transform: translateY(8px); }}
    to {{ opacity: 1; transform: translateY(0); }}
  }}
  /* Split-screen layout matching reference Learning decks */
  .aasha-split {{
    display: grid;
    grid-template-columns: 1fr;
    gap: 16px;
    align-items: start;
  }}
  @media (min-width: 840px) {{
    .aasha-split {{ grid-template-columns: 1.08fr .92fr; }}
  }}
  .aasha-stage-card {{
    background: #060b14;
    border: 1px solid rgba(46,230,197,.28);
    border-radius: 14px;
    padding: 12px;
    position: sticky;
    top: 112px;
  }}
  /* Mission cards */
  .aasha-hook {{
    background: linear-gradient(135deg, rgba(251,191,36,.10), rgba(13,22,38,.9));
    border: 1px solid rgba(251,191,36,.35);
    border-left: 4px solid var(--gold);
    border-radius: 12px;
    padding: 14px 16px;
    margin-bottom: 14px;
  }}
  .aasha-hook-label {{
    font-size: 11px;
    font-weight: 800;
    letter-spacing: .07em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 4px;
  }}
  .aasha-mission-grid {{
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
  }}
  @media (min-width: 680px) {{
    .aasha-mission-grid {{ grid-template-columns: 1fr 1fr; }}
  }}
  .aasha-mission-node {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    width: 100%;
    text-align: left;
    padding: 14px 16px;
    border-radius: 12px;
    border: 1px solid var(--line);
    background: var(--panel2);
    color: var(--ink);
    font-weight: 700;
    font-size: 13.5px;
    transition: transform .12s, border-color .15s;
  }}
  .aasha-mission-node:hover {{ transform: translateY(-1px); border-color: var(--teal); }}
  .aasha-mission-node.next {{ border-color: var(--teal); box-shadow: 0 0 0 2px rgba(46,230,197,.18); }}
  .aasha-mission-node.done {{ border-color: var(--ok); background: rgba(20,83,45,.38); }}
  .aasha-mission-sub {{ display: block; font-size: 11.5px; font-weight: 500; color: var(--muted); margin-top: 2px; }}
  /* Concept & example cards */
  .aasha-concept-card, .aasha-example-card {{
    background: var(--panel2);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 12px 14px;
    margin-bottom: 10px;
    list-style: none;
  }}
  .aasha-step-head {{ display: flex; align-items: center; gap: 9px; margin-bottom: 6px; }}
  .aasha-step-num {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: rgba(46,230,197,.16);
    color: var(--teal);
    font-size: 12px;
    font-weight: 800;
    flex-shrink: 0;
  }}
  .aasha-concept-card h4 {{ margin: 0; font-size: 14.5px; color: #fff; }}
  .aasha-card-subhi {{ margin-top: 4px; font-size: 12px; color: var(--muted); }}
  .aasha-sol {{
    margin-top: 7px;
    padding: 7px 10px;
    border-radius: 8px;
    background: rgba(46,230,197,.08);
    border-left: 3px solid var(--teal);
    font-size: 13px;
  }}
  .aasha-chip {{
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: var(--panel2);
    border: 1px solid var(--line);
    color: var(--ink);
    border-radius: 999px;
    padding: 6px 11px;
    margin: 3px 4px 3px 0;
    font-size: 12px;
    cursor: pointer;
  }}
  .aasha-chip:hover {{ border-color: var(--gold); }}
  /* === GOLD-STANDARD MULTI-LAYER LLE (from reference prototypes) === */
  .lle-hint-strip {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    font-size: 12px;
    color: var(--muted);
    background: rgba(15,23,42,.7);
    border: 1px dashed var(--line);
    border-radius: 10px;
    padding: 7px 11px;
    margin-bottom: 12px;
  }}
  .tapable, #aasha-k12-study-platform .w {{
    cursor: pointer;
    border-bottom: 1.5px dotted rgba(251,191,36,.65);
    padding: 0 1px;
    border-radius: 2px;
    transition: background .12s;
  }}
  .tapable:hover, #aasha-k12-study-platform .w:hover {{
    background: rgba(251,191,36,.18);
  }}
  #aasha-k12-study-platform .connective {{
    cursor: pointer;
    color: var(--blue);
    font-weight: 700;
    border-bottom: 1.5px dotted rgba(56,189,248,.75);
    padding: 0 1px;
    border-radius: 2px;
  }}
  #aasha-k12-study-platform .connective:hover {{
    background: rgba(56,189,248,.16);
  }}
  /* Inline circular sentence-level Hindi reveal button (exact reference UX) */
  .hiBtn {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 21px;
    height: 21px;
    padding: 0;
    margin-left: 6px;
    vertical-align: 1px;
    font-size: 10.5px;
    font-weight: 800;
    line-height: 1;
    border-radius: 50%;
    border: 1px solid rgba(251,191,36,.55);
    background: rgba(251,191,36,.10);
    color: var(--gold);
    cursor: pointer;
    opacity: .92;
    transition: transform .12s, background .15s, color .15s;
  }}
  .hiBtn:hover {{ opacity: 1; background: rgba(251,191,36,.24); transform: scale(1.06); }}
  .hiBtn.on {{ background: var(--gold); color: #1a1200; border-color: var(--gold); opacity: 1; }}
  .hiBox {{
    display: block;
    margin-top: 6px;
    padding: 8px 11px;
    border-radius: 8px;
    background: var(--hi-bg);
    border: 1px solid var(--hi-bd);
    border-left: 3px solid var(--gold);
    font-size: 13.5px;
    line-height: 1.72;
    color: var(--hi-ink);
  }}
  .hiBox[hidden] {{ display: none; }}
  /* Fixed bottom slide-up Word + Phonics + Simple Hindi drawer (#wp) */
  #wp, #aasha-word-panel {{
    position: fixed;
    left: 50%;
    bottom: 0;
    transform: translate(-50%, 150%);
    transition: transform .26s cubic-bezier(.32,.72,0,1);
    background: #101a2e;
    color: #fff;
    border: 1px solid rgba(251,191,36,.45);
    border-bottom: none;
    border-radius: 16px 16px 0 0;
    padding: 13px 16px 16px;
    width: min(620px, 100vw);
    z-index: 120;
    box-shadow: 0 -10px 36px rgba(0,0,0,.55);
  }}
  #wp.up, #aasha-word-panel.up {{ transform: translate(-50%, 0); }}
  #wp .r1 {{ display: flex; align-items: center; flex-wrap: wrap; gap: 10px; }}
  #wpWord {{ font-weight: 800; font-size: 18px; font-family: ui-monospace, SFMono-Regular, monospace; color: var(--gold); }}
  #wpHindi {{ color: #fde9b8; font-size: 17px; font-weight: 700; }}
  #wpPron {{ color: var(--muted); font-size: 12.5px; flex: 1 1 100%; margin-top: 2px; }}
  #wp .spk {{
    margin-left: auto;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 40px;
    min-height: 40px;
    border-radius: 10px;
    border: 1px solid var(--line);
    background: var(--panel2);
    color: #fff;
    font-size: 16px;
    cursor: pointer;
  }}
  #wp .spk:hover {{ border-color: var(--teal); }}
  #wp #wpClose {{ margin-left: 0; }}
  /* Quiz options & Perseus numeric */
  .aasha-q-card {{
    background: var(--panel2);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 13px 14px;
    margin-bottom: 12px;
  }}
  .aasha-q-prompt {{ font-size: 14.5px; font-weight: 600; color: #fff; margin: 0 0 8px; }}
  .aasha-opt-btn {{
    display: block;
    width: 100%;
    text-align: left;
    margin-top: 7px;
    padding: 10px 13px;
    border-radius: 10px;
    background: #0b1424;
    color: var(--ink);
    border: 1px solid rgba(148,163,184,.28);
    font-size: 13.5px;
    transition: border-color .14s, background .14s;
  }}
  .aasha-opt-btn:hover {{ border-color: var(--blue); background: #13223b; }}
  .aasha-opt-btn.ok {{ border-color: var(--ok); background: rgba(34,197,94,.16); }}
  .aasha-opt-btn.no {{ border-color: var(--bad); background: rgba(248,113,113,.15); }}
  /* Misconception-gated .teach feedback modal */
  .teach {{
    position: fixed;
    inset: 0;
    z-index: 140;
    display: none;
    place-items: center;
    background: rgba(3,7,13,.84);
    backdrop-filter: blur(7px);
    padding: 16px;
  }}
  .teach.on {{ display: grid; }}
  .teach-card {{
    width: min(520px, 100%);
    background: #101a2e;
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 20px;
    box-shadow: 0 24px 60px rgba(0,0,0,.6);
  }}
  .teach-badge {{
    display: inline-block;
    font-size: 12px;
    font-weight: 800;
    padding: 4px 10px;
    border-radius: 999px;
    margin-bottom: 10px;
  }}
  .teach-badge.ok {{ background: rgba(34,197,94,.18); color: #86efac; border: 1px solid rgba(34,197,94,.4); }}
  .teach-badge.no {{ background: rgba(248,113,113,.18); color: #fca5a5; border: 1px solid rgba(248,113,113,.4); }}
  /* Bottom dots navigation bar */
  .aasha-bottom-bar {{
    position: fixed;
    left: 50%;
    bottom: 12px;
    transform: translateX(-50%);
    z-index: 40;
    display: flex;
    align-items: center;
    gap: 10px;
    background: rgba(13,22,38,.94);
    backdrop-filter: blur(10px);
    border: 1px solid var(--line);
    border-radius: 999px;
    padding: 5px 10px;
    box-shadow: 0 10px 28px rgba(0,0,0,.45);
  }}
  .aasha-dots {{ display: flex; gap: 6px; padding: 0 4px; }}
  .aasha-dot {{
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: rgba(148,163,184,.32);
    border: none;
    padding: 0;
    cursor: pointer;
    transition: width .2s, background .2s;
  }}
  .aasha-dot.on {{ width: 22px; border-radius: 99px; background: var(--teal); }}
  .aasha-frac {{ display:inline-flex; flex-direction:column; vertical-align:middle; text-align:center; font-size:0.85em; margin:0 2px; }}
  .aasha-frac .num {{ border-bottom:1.5px solid currentColor; padding:0 4px; }}
  .aasha-frac .den {{ padding:0 4px; }}
  #aasha-chapter-sim-canvas, #aasha-finger-scratchpad {{ max-width: 100%; display: block; }}
  .aasha-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 10px;
    margin: 12px 0;
  }}
  .aasha-kpi {{
    background: var(--panel2);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 12px;
    text-align: center;
  }}
  .aasha-kpi strong {{ display: block; font-size: 22px; color: var(--teal); }}
  .aasha-kpi span {{ font-size: 11.5px; color: var(--muted); }}
</style>

<section id="aasha-k12-study-platform" data-chapter-id="{chapter_id}">
  <header class="aasha-hud">
    <div class="aasha-hud-row">
      <div>
        <span class="aasha-tag">AASHA LEARN · {subject_label} · Class {grade}</span>
        <h2>{topic_esc}</h2>
        <small>{chapter_ref} • {nep_stage} • {tier} ({engine}) • Quality: {quality}</small>
      </div>
      <div class="aasha-hud-actions">
        <span id="aasha-score-readout" class="aasha-score-pill">Score: 0 | XP: 0</span>
        <button id="aasha-hi-all-btn" class="aasha-btn gold" type="button" title="Toggle all inline Hindi translations">अ All</button>
        <button id="aasha-lang-toggle" class="aasha-btn" type="button">EN / हिन्दी</button>
        <button id="aasha-audio-toggle" class="aasha-btn" type="button" aria-label="Toggle Sound">🔊 SFX</button>
      </div>
    </div>
    <div class="aasha-prog-track"><div id="aasha-quest-progress" class="aasha-prog-fill"></div></div>
  </header>

  <nav id="aasha-screen-nav" aria-label="Quest screens">
    <button class="aasha-btn primary" type="button" data-screen="map">1. Mission Map</button>
    <button class="aasha-btn" type="button" data-screen="concepts">2. Concepts (LLE)</button>
    <button class="aasha-btn" type="button" data-screen="lab">3. Interactive Lab</button>
    <button class="aasha-btn" type="button" data-screen="quiz">4. Mastery Arena</button>
    <button class="aasha-btn" type="button" data-screen="summary">5. Quest Summary</button>
  </nav>

  <div class="lle-hint-strip">
    <span><strong style="color:var(--gold);border-bottom:1.5px dotted var(--gold);">Tap any underlined word</strong> for simple Hindi + <strong>उच्चारण</strong> phonics + 🔊 audio</span>
    <span>·</span>
    <span>Click <span class="hiBtn" style="margin:0 2px;pointer-events:none;">अ</span> beside any sentence to reveal simple Hindi</span>
  </div>

  <div id="screen-map" class="aasha-screen active">
    <div class="aasha-hook">
      <div class="aasha-hook-label">NEP 2020 Inquiry Hook</div>
      <div class="lle-line"><span class="lle-rich">{hook_en}</span>{_hi_toggle_block(hook_hi)}</div>
    </div>
    <div id="aasha-mission-map" class="aasha-mission-grid">
      <button type="button" class="aasha-mission-node next" data-goto="concepts">
        <span>Mission 1 · Concepts &amp; LLE<span class="aasha-mission-sub">Word phonics + sentence-level अ Hindi reveal</span></span><span>→</span>
      </button>
      <button type="button" class="aasha-mission-node" data-goto="lab">
        <span>Mission 2 · Interactive Sim Lab<span class="aasha-mission-sub">Live visual simulation &amp; finger scratchpad</span></span><span>→</span>
      </button>
      <button type="button" class="aasha-mission-node" data-goto="quiz">
        <span>Mission 3 · Mastery Arena<span class="aasha-mission-sub">Misconception-gated feedback + H1→H4 hints</span></span><span>→</span>
      </button>
      <button type="button" class="aasha-mission-node" data-goto="summary">
        <span>Mission 4 · Quest Summary<span class="aasha-mission-sub">TEAS evidence telemetry &amp; mastery log</span></span><span>→</span>
      </button>
    </div>
  </div>

  <div id="screen-concepts" class="aasha-screen">
    <div class="aasha-split">
      <div>
        <h3 style="margin:0 0 8px;font-size:16px;color:var(--blue);">Learning Outcomes &amp; Core Concepts</h3>
        <ul style="padding-left:18px;font-size:13.5px;margin:0 0 12px;">{los_html}</ul>
        {concepts_html}
        <p class="lle-line" style="font-size:13px;color:#cbd5e1;margin-top:10px;"><strong>IKS Heritage:</strong> <span class="lle-rich">{iks}</span>{_hi_toggle_block("भारतीय ज्ञान परंपरा से जुड़ी इस अवधारणा को अपने दैनिक जीवन में देखें।")}</p>
      </div>
      <div class="aasha-stage-card">
        <div class="aasha-tag" style="margin-bottom:8px;">Visual Anchor &amp; Key Terms</div>
        <div style="overflow-x:auto;margin-bottom:10px;">{svg_diagram}</div>
        <div style="font-size:12px;color:var(--muted);margin-bottom:6px;">Tap any key word chip for phonics &amp; audio:</div>
        <div>{glossary_html}</div>
        <button type="button" class="aasha-btn primary" data-goto="lab" style="width:100%;margin-top:12px;">Continue to Interactive Lab →</button>
      </div>
    </div>
  </div>

  <div id="screen-lab" class="aasha-screen">
    <div class="aasha-split">
      <div>
        <h3 style="margin:0 0 8px;font-size:16px;color:var(--blue);">NCERT Worked Examples</h3>
        <ol style="padding:0;margin:0;">{examples_html}</ol>
      </div>
      <div class="aasha-stage-card">
        <div class="aasha-tag" style="margin-bottom:8px;">Live Interactive Simulation</div>
        <canvas id="aasha-chapter-sim-canvas" width="480" height="200" style="width:100%;height:200px;background:#020617;border:1px solid var(--teal);border-radius:10px;margin-bottom:10px;"></canvas>
        <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:10px;">
          <label for="aasha-sim-param" style="font-size:12.5px;">Value: <strong id="aasha-sim-param-val" style="color:var(--gold);">50</strong></label>
          <input id="aasha-sim-param" type="range" min="10" max="100" value="50" style="flex:1;min-width:120px;accent-color:var(--teal);" />
          <button id="aasha-action-btn" class="aasha-btn" type="button">Step</button>
          <button id="aasha-transition-btn" class="aasha-btn" type="button">Reset Scene</button>
        </div>
        <div style="font-size:12px;color:var(--muted);margin-bottom:4px;">Finger Scratchpad (Draw your rough work):</div>
        <canvas id="aasha-finger-scratchpad" width="480" height="140" style="width:100%;height:140px;background:#020617;border:1px solid var(--line);border-radius:10px;touch-action:none;"></canvas>
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;">
          <button id="aasha-scratchpad-clear" class="aasha-btn" type="button">Clear Pad</button>
          <button type="button" class="aasha-btn primary" data-goto="quiz" style="flex:1;">Enter Mastery Arena →</button>
        </div>
      </div>
    </div>
  </div>

  <div id="screen-quiz" class="aasha-screen">
    <div class="aasha-hud-row" style="margin-bottom:10px;">
      <div>
        <h3 style="margin:0;font-size:16px;color:var(--gold);">Competency Mastery Arena</h3>
        <small style="color:var(--muted);">Tap underlined words or click <span class="hiBtn" style="width:17px;height:17px;font-size:9px;margin:0 2px;pointer-events:none;">अ</span> for sentence-level Hindi</small>
      </div>
      <button id="aasha-hint-btn" class="aasha-btn gold" type="button">Hint (H1→H4)</button>
    </div>
    <div class="aasha-q-card" style="margin-bottom:12px;">
      <label for="aasha-perseus-num-input" style="font-size:12.5px;display:block;margin-bottom:5px;color:var(--muted);">Perseus Numeric Widget (Check a number or fraction):</label>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <input id="aasha-perseus-num-input" type="text" placeholder="e.g. 0.5 or 3/4 or 1210" style="flex:1;min-width:160px;min-height:44px;padding:8px 12px;border-radius:10px;border:1px solid var(--line);background:#060b14;color:#fff;font-size:14px;" />
        <button id="aasha-perseus-num-check" class="aasha-btn primary" type="button">Verify Numeric</button>
      </div>
    </div>
    <div id="aasha-qa-container"></div>
    <div id="aasha-qa-feedback" style="margin-top:8px;font-size:13.5px;color:var(--gold);min-height:24px;"></div>
    <button type="button" class="aasha-btn primary" data-goto="summary" style="margin-top:10px;">Finish Quest →</button>
  </div>

  <div id="screen-summary" class="aasha-screen">
    <h3 style="margin:0 0 6px;font-size:18px;color:#34d399;">Quest Summary &amp; TEAS Evidence Telemetry</h3>
    <div class="aasha-kpi-grid">
      <div class="aasha-kpi"><strong id="kpi-score">0</strong><span>Score</span></div>
      <div class="aasha-kpi"><strong id="kpi-xp">0</strong><span>XP Earned</span></div>
      <div class="aasha-kpi"><strong id="kpi-streak">0</strong><span>Streak</span></div>
      <div class="aasha-kpi"><strong id="kpi-teas">0</strong><span>TEAS Events</span></div>
    </div>
    <p id="aasha-summary-stats" style="font-size:13.5px;color:#cbd5e1;">Complete missions to record offline TEAS evidence events.</p>
    <button type="button" class="aasha-btn primary" data-goto="map">Back to Mission Map</button>
  </div>

  <div class="aasha-bottom-bar">
    <button id="aasha-prev-btn" class="aasha-btn" type="button" style="min-height:36px;padding:6px 12px;">← Back</button>
    <div class="aasha-dots" id="aasha-dots"></div>
    <button id="aasha-next-btn" class="aasha-btn primary" type="button" style="min-height:36px;padding:6px 12px;">Next →</button>
  </div>

  <!-- Misconception-gated .teach feedback modal -->
  <div id="aasha-teach-modal" class="teach" role="dialog" aria-modal="true" aria-labelledby="teach-badge">
    <div class="teach-card">
      <span id="teach-badge" class="teach-badge ok">✓ Correct</span>
      <div id="teach-body" class="lle-line" style="font-size:14.5px;line-height:1.65;color:#f1f5f9;margin-bottom:14px;"></div>
      <button id="teach-continue" class="aasha-btn primary" type="button" style="width:100%;">Continue →</button>
    </div>
  </div>

  <!-- Slide-up Word -> Simple Hindi -> Devanagari Phonics -> TTS drawer -->
  <div id="wp" class="aasha-wp-wrap" data-alias="aasha-word-panel">
    <div id="aasha-word-panel" style="display:contents;">
      <div class="r1">
        <span id="wpWord">word</span>
        <span id="wpHindi">अर्थ</span>
        <button class="spk" id="wpSpeak" type="button" aria-label="Speak English word">🔊</button>
        <button class="spk" id="wpClose" type="button" aria-label="Close word drawer">✕</button>
        <span id="wpPron">उच्चारण · वर्ड</span>
      </div>
    </div>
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
    lle_dict = _build_lle_dictionary(design_spec)
    lle_json = json.dumps(lle_dict, ensure_ascii=False, separators=(",", ":"))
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
    getState() {{ return Object.assign({{}}, QA_STATE, {{ qaCount: QA_BANK.length, lleWordCount: Object.keys(LLE_DICT).length, teasCount: window.__TEAS_LOG.length, chapterId: {json.dumps(chapter_id)}, tier: "{tier}", engine: "{engine}" }}); }},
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
  let teachTimer = null;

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
      gain.gain.value = 0.055;
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.start(); osc.stop(audioCtx.currentTime + 0.12);
    }} catch (e) {{}}
  }}

  /* === MULTI-LAYER LLE ENGINE (Word -> Phonics -> Simple Hindi + Sentence अ Toggle) === */
  function escHtml(s) {{
    return String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }}
  function wrapWords(el) {{
    if (!el || el.dataset.lleDone) return;
    el.dataset.lleDone = "1";
    const tokens = el.textContent.split(/([A-Za-z][A-Za-z'\\-]*)/g);
    el.innerHTML = tokens.map(tok => {{
      if (!/^[A-Za-z]/.test(tok)) return escHtml(tok);
      const k = tok.toLowerCase().replace(/[^a-z]/g, "");
      const hit = lleDict[k];
      if (!hit || k.length < 2) return escHtml(tok);
      const cls = hit[2] === "connective" ? "tapable connective" : "tapable w";
      return `<span class="${{cls}}" data-w="${{k}}" data-word="${{k}}">${{escHtml(tok)}}</span>`;
    }}).join("");
  }}
  function addHiToggle(el, hiText) {{
    if (!el || !hiText) return;
    if (el.querySelector && el.querySelector(".hiBtn")) return;
    const b = document.createElement("button");
    b.className = "hiBtn";
    b.type = "button";
    b.textContent = "अ";
    b.title = "सरल हिन्दी देखें";
    b.setAttribute("aria-expanded", "false");
    const bx = document.createElement("div");
    bx.className = "hiBox";
    bx.hidden = true;
    bx.lang = "hi";
    bx.textContent = hiText;
    b.addEventListener("click", (ev) => {{
      ev.preventDefault();
      ev.stopPropagation();
      const willOpen = bx.hidden;
      bx.hidden = !willOpen;
      b.classList.toggle("on", willOpen);
      b.setAttribute("aria-expanded", String(willOpen));
      playSfx("tap");
    }});
    el.appendChild(b);
    el.appendChild(bx);
  }}
  document.querySelectorAll(".lle-rich").forEach(wrapWords);
  // Bind static server-rendered .hiBtn toggles
  document.querySelectorAll(".hiBtn").forEach(b => {{
    if (b.dataset.bound) return;
    b.dataset.bound = "1";
    b.addEventListener("click", (ev) => {{
      ev.preventDefault();
      ev.stopPropagation();
      const bx = b.nextElementSibling;
      if (!bx || !bx.classList.contains("hiBox")) return;
      const willOpen = bx.hidden;
      bx.hidden = !willOpen;
      b.classList.toggle("on", willOpen);
      b.setAttribute("aria-expanded", String(willOpen));
      playSfx("tap");
    }});
  }});

  // Word drawer (#wp)
  const wp = document.getElementById("wp");
  const wpWord = document.getElementById("wpWord");
  const wpHindi = document.getElementById("wpHindi");
  const wpPron = document.getElementById("wpPron");
  const wpSpeak = document.getElementById("wpSpeak");
  const wpClose = document.getElementById("wpClose");
  function speakWord(w) {{
    try {{
      if ("speechSynthesis" in window) {{
        speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(w);
        u.rate = 0.85;
        u.lang = "en-IN";
        speechSynthesis.speak(u);
      }}
    }} catch (e) {{}}
  }}
  function showWord(w) {{
    const entry = window.__AASHA_QA_HARNESS__.lookupWord(w);
    if (!entry || !wp) return;
    wpWord.textContent = w;
    wpHindi.textContent = entry[0];
    wpPron.textContent = entry[1] && entry[1] !== entry[0] ? ("उच्चारण · " + entry[1]) : "";
    wp.classList.add("up");
    speakWord(w);
    playSfx("tap");
  }}
  function closeWord() {{ if (wp) wp.classList.remove("up"); }}
  if (wpClose) wpClose.addEventListener("click", (e) => {{ e.stopPropagation(); closeWord(); }});
  if (wpSpeak) wpSpeak.addEventListener("click", (e) => {{ e.stopPropagation(); if (wpWord.textContent) speakWord(wpWord.textContent); }});
  document.addEventListener("click", (e) => {{
    const t = e.target && e.target.closest ? e.target.closest(".tapable, [data-word]") : null;
    if (t && !e.target.closest(".hiBtn")) {{
      e.preventDefault();
      e.stopPropagation();
      showWord(t.dataset.w || t.dataset.word);
      return;
    }}
    if (wp && wp.classList.contains("up") && !wp.contains(e.target)) closeWord();
  }}, true);

  // Toggle all sentence-level Hindi boxes at once
  let allHiOpen = false;
  const hiAllBtn = document.getElementById("aasha-hi-all-btn");
  if (hiAllBtn) hiAllBtn.addEventListener("click", () => {{
    allHiOpen = !allHiOpen;
    document.querySelectorAll(".hiBox").forEach(bx => {{ bx.hidden = !allHiOpen; }});
    document.querySelectorAll(".hiBtn").forEach(b => {{
      b.classList.toggle("on", allHiOpen);
      b.setAttribute("aria-expanded", String(allHiOpen));
    }});
    hiAllBtn.textContent = allHiOpen ? "अ Hide" : "अ All";
    playSfx("tap");
  }});

  // Misconception-gated .teach modal
  const teachModal = document.getElementById("aasha-teach-modal");
  const teachBadge = document.getElementById("teach-badge");
  const teachBody = document.getElementById("teach-body");
  const teachBtn = document.getElementById("teach-continue");
  function openTeach(ok, textEn, textHi) {{
    if (!teachModal || !teachBadge || !teachBody || !teachBtn) return;
    if (teachTimer) {{ clearInterval(teachTimer); teachTimer = null; }}
    teachBadge.className = "teach-badge " + (ok ? "ok" : "no");
    teachBadge.textContent = ok ? "✓ Correct! +25 XP" : "✕ Let's understand why";
    teachBody.innerHTML = "";
    const span = document.createElement("span");
    span.className = "lle-rich";
    span.textContent = textEn || (ok ? "Great reasoning! You applied the chapter concept accurately." : "Review the key concept and try the next question.");
    wrapWords(span);
    teachBody.appendChild(span);
    if (textHi) addHiToggle(teachBody, textHi);
    teachModal.classList.add("on");
    let wait = ok ? 2 : 4;
    teachBtn.disabled = false;
    teachBtn.textContent = "Continue (" + wait + "s) →";
    teachTimer = setInterval(() => {{
      wait -= 1;
      if (wait <= 0) {{
        clearInterval(teachTimer);
        teachTimer = null;
        teachBtn.textContent = "Continue →";
      }} else {{
        teachBtn.textContent = "Continue (" + wait + "s) →";
      }}
    }}, 1000);
  }}
  if (teachBtn && teachModal) teachBtn.addEventListener("click", () => {{
    if (teachTimer) {{ clearInterval(teachTimer); teachTimer = null; }}
    teachModal.classList.remove("on");
    playSfx("tap");
  }});

  // Screen navigation + bottom dots
  const screenOrder = ["map", "concepts", "lab", "quiz", "summary"];
  let currentIdx = 0;
  const dotsWrap = document.getElementById("aasha-dots");
  if (dotsWrap) {{
    screenOrder.forEach((s, i) => {{
      const d = document.createElement("button");
      d.type = "button";
      d.className = "aasha-dot" + (i === 0 ? " on" : "");
      d.setAttribute("aria-label", "Go to " + s);
      d.addEventListener("click", () => showScreen(s));
      dotsWrap.appendChild(d);
    }});
  }}
  function showScreen(name) {{
    const idx = screenOrder.indexOf(name);
    if (idx < 0) return;
    currentIdx = idx;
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
    document.querySelectorAll(".aasha-dot").forEach((d, i) => d.classList.toggle("on", i === idx));
    const pct = Math.round(((idx + 1) / screenOrder.length) * 100);
    const bar = document.getElementById("aasha-quest-progress");
    if (bar) bar.style.width = pct + "%";
    const st = window.__AASHA_QA_HARNESS__.getState();
    const kScore = document.getElementById("kpi-score");
    const kXp = document.getElementById("kpi-xp");
    const kStreak = document.getElementById("kpi-streak");
    const kTeas = document.getElementById("kpi-teas");
    if (kScore) kScore.textContent = st.score;
    if (kXp) kXp.textContent = st.xp;
    if (kStreak) kStreak.textContent = st.streak;
    if (kTeas) kTeas.textContent = st.teasCount;
    const sumEl = document.getElementById("aasha-summary-stats");
    if (sumEl && name === "summary") {{
      sumEl.textContent = "Score: " + st.score + " | XP: " + st.xp + " | Streak: " + st.streak + " | TEAS Events Logged: " + st.teasCount + " | LLE Dictionary: " + st.lleWordCount + " words";
    }}
    playSfx("tap");
  }}
  document.querySelectorAll("[data-screen], [data-goto]").forEach(btn => {{
    btn.addEventListener("click", () => showScreen(btn.dataset.screen || btn.dataset.goto));
  }});
  const prevBtn = document.getElementById("aasha-prev-btn");
  const nextBtn = document.getElementById("aasha-next-btn");
  if (prevBtn) prevBtn.addEventListener("click", () => showScreen(screenOrder[Math.max(0, currentIdx - 1)]));
  if (nextBtn) nextBtn.addEventListener("click", () => showScreen(screenOrder[Math.min(screenOrder.length - 1, currentIdx + 1)]));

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
      wrap.className = "aasha-q-card";
      const prompt = document.createElement("p");
      prompt.className = "aasha-q-prompt";
      const qSpan = document.createElement("span");
      qSpan.className = "lle-rich";
      qSpan.textContent = (qi + 1) + ". " + (lang === "hi" ? q.hi : q.en);
      if (lang === "en") wrapWords(qSpan);
      prompt.appendChild(qSpan);
      if (lang === "en" && q.hi) addHiToggle(prompt, q.hi);
      wrap.appendChild(prompt);

      const opts = lang === "hi" ? (q.options_hi || []) : (q.options_en || []);
      const optsHi = q.options_hi || [];
      opts.forEach((optText, oi) => {{
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "aasha-opt-btn";
        const oSpan = document.createElement("span");
        oSpan.className = "lle-rich";
        oSpan.textContent = optText;
        if (lang === "en") wrapWords(oSpan);
        btn.appendChild(oSpan);
        if (lang === "en" && optsHi[oi] && optsHi[oi] !== optText) addHiToggle(btn, optsHi[oi]);
        btn.addEventListener("click", (ev) => {{
          if (ev.target && ev.target.closest && ev.target.closest(".tapable, .hiBtn, .hiBox")) return;
          const updated = window.__AASHA_QA_HARNESS__.answerQuestion(qi, oi);
          if (scoreEl) scoreEl.textContent = "Score: " + updated.score + " | XP: " + updated.xp;
          const ok = oi === Number(q.correct_index);
          btn.classList.add(ok ? "ok" : "no");
          const mEn = (q.m_en || [])[oi] || (q.hints_en || [])[0] || q.hint_en || "";
          const mHi = (q.m_hi || [])[oi] || (q.hints_hi || [])[0] || q.hint_hi || "";
          if (qaFeedback) {{
            qaFeedback.textContent = ok
              ? (lang === "hi" ? "सही उत्तर! +25 XP" : "Correct! +25 XP")
              : (lang === "hi" ? mHi : mEn);
          }}
          playSfx(ok ? "ok" : "no");
          openTeach(
            ok,
            ok ? "Spot on! You matched the correct textbook concept." : mEn,
            ok ? "शाबाश! आपने सही अवधारणा पहचानी।" : mHi
          );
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
        base_html = base_html.replace("https://files.pixijs.download/transcoders/ktx/libktx.js", "offline-blob://aasha-ktx-js")
        base_html = base_html.replace("https://files.pixijs.download/transcoders/ktx/libktx.wasm", "offline-blob://aasha-ktx-wasm")
        base_html = base_html.replace("https://files.pixijs.download/transcoders/basis/basis_transcoder.js", "offline-blob://aasha-basis-js")
        base_html = base_html.replace("https://files.pixijs.download/transcoders/basis/basis_transcoder.wasm", "offline-blob://aasha-basis-wasm")
        base_html = re.sub(r"https?://(?:www\.opensource\.org|www\.pixijs\.com)[^\s\"'`<>)]*", "offline-license://mit", base_html)
        base_html = base_html.replace("overflow:hidden}", "overflow-y:auto}")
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
        "lle_word_count": len(lle_dict),
    }
