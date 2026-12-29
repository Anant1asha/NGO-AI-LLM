"""K-12 Anuvaad OCR Corpus bridge & Multi-Widget (AVR + MECH) fusion prototype.

Read-only against canonical SQLite registries (`data/k12_resource_registry.sqlite3`
and `aasha_operational.db`). Never auto-downloads external S3 archives, never
mutates canonical DBs, and marks all compiled prototypes as `PENDING_REVIEW`.
"""

from __future__ import annotations

import html as html_lib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from aasha.orchestrator.book_to_html_compiler import (
    _sanitize_external_urls,
    compile_book_to_html_modules,
)

ANUVAAD_SOURCE_ID = "github.project-anuvaad.anuvaad-ocr-corpus"

# Deterministic keyword routing across all 21 reusable AVR-P301..P321 widgets
AVR_CATALOG_RULES: List[tuple[str, str, str, Sequence[str]]] = [
    ("AVR-P301", "Number Line Marker", "maths", ("number line", "integer", "counting", "decimal", "scale", "number", "place value")),
    ("AVR-P302", "Fraction Strip", "maths", ("fraction", "ratio", "proportion", "half", "quarter", "roti", "pizza", "percent", "division")),
    ("AVR-P303", "Shape Transformer", "maths", ("shape", "triangle", "circle", "square", "angle", "geometry", "area", "perimeter", "pattern")),
    ("AVR-P304", "Timeline Scrubber", "social", ("timeline", "history", "century", "era", "year", "freedom", "empire", "dynasty", "festival")),
    ("AVR-P305", "Process Branch", "science", ("cycle", "evaporation", "condensation", "process", "water", "photosynthesis", "stage", "step")),
    ("AVR-P306", "Hotspot Reveal", "evs", ("family", "community", "plant", "body", "organ", "map", "habitat", "animal", "season", "diagram")),
    ("AVR-P307", "Layer Reveal", "evs", ("layer", "soil", "earth", "atmosphere", "mela", "structure", "skin", "slice")),
    ("AVR-P308", "Node Connector", "science", ("food chain", "ecosystem", "network", "connect", "relation", "match", "web", "classification")),
    ("AVR-P309", "Grid Coordinate Picker", "maths", ("coordinate", "graph", "grid", "plot", "axis", "symmetry", "matrix", "map grid")),
    ("AVR-P310", "Distance Ruler", "maths", ("distance", "length", "meter", "metre", "km", "travel", "measure", "ruler", "speed", "height")),
    ("AVR-P311", "Particle Temperature", "science", ("temperature", "heat", "thermal", "solid", "liquid", "gas", "boiling", "melting", "particle")),
    ("AVR-P312", "Particle Diffusion", "science", ("diffusion", "osmosis", "smell", "spread", "mix", "concentration", "membrane")),
    ("AVR-P313", "Atom Builder", "science", ("atom", "electron", "proton", "neutron", "element", "molecule", "periodic", "ion", "valency")),
    ("AVR-P314", "Switch Circuit", "science", ("circuit", "electric", "current", "voltage", "ohm", "switch", "bulb", "battery", "conductor")),
    ("AVR-P315", "Logic Gate", "cs", ("logic", "boolean", "binary", "logic gate", "and gate", "or gate", "not gate", "computer", "algorithm", "code")),
    ("AVR-P316", "System Flow", "science", ("system", "flow", "energy", "digestive", "respiratory", "blood", "solar", "input", "output")),
    ("AVR-P317", "Parameterized Spring", "science", ("force", "spring", "motion", "elastic", "hooke", "mass", "acceleration", "vibration", "wave")),
    ("AVR-P318", "Population Growth", "social", ("population", "growth", "bacteria", "cell", "exponential", "compound", "interest", "trend")),
    ("AVR-P319", "Projectile Explorer", "science", ("projectile", "gravity", "parabola", "trajectory", "angle", "throw", "kinematics", "quadratic")),
    ("AVR-P320", "Bar Data Manipulator", "maths", ("bar", "data", "chart", "statistics", "mean", "median", "table", "survey", "frequency")),
    ("AVR-P321", "Cause Effect Reveal", "social", ("cause", "effect", "climate", "pollution", "consequence", "impact", "reason", "change")),
]

# Deterministic default mechanics mapping when operational DB is queried
MECH_PRIORITY_BY_SUBJECT: Dict[str, Sequence[str]] = {
    "maths": ("MECH-CANVAS-TACTILE", "MECH-ARENA-ROUNDS", "MECH-PHET-EMBED"),
    "math": ("MECH-CANVAS-TACTILE", "MECH-ARENA-ROUNDS", "MECH-PHET-EMBED"),
    "mathematics": ("MECH-CANVAS-TACTILE", "MECH-ARENA-ROUNDS", "MECH-PHET-EMBED"),
    "science": ("MECH-CRICKET-INNINGS", "MECH-ARENA-ROUNDS", "MECH-PHET-EMBED"),
    "physics": ("MECH-CRICKET-INNINGS", "MECH-ARENA-ROUNDS", "MECH-PHET-EMBED"),
    "chemistry": ("MECH-CRICKET-INNINGS", "MECH-ARENA-ROUNDS", "MECH-LPG-GLOSSARY-SAN"),
    "biology": ("MECH-CRICKET-INNINGS", "MECH-LPG-GLOSSARY-SAN", "MECH-ARENA-ROUNDS"),
    "evs": ("MECH-ARENA-ROUNDS", "MECH-LPG-GLOSSARY-SAN", "MECH-CANVAS-TACTILE"),
    "social": ("MECH-LPG-GLOSSARY-SAN", "MECH-ARENA-ROUNDS", "MECH-CRICKET-INNINGS"),
    "english": ("MECH-LPG-GLOSSARY-SAN", "MECH-ARENA-ROUNDS"),
    "hindi": ("MECH-LPG-GLOSSARY-SAN", "MECH-ARENA-ROUNDS"),
    "cs": ("MECH-ARENA-ROUNDS", "MECH-CRICKET-INNINGS"),
}


def load_anuvaad_k12_index(registry_db_path: Path) -> Dict[str, Any]:
    """Read-only index of all K-12 (Grades 1-12) assets in `anuvaad-ocr-corpus`."""
    if not registry_db_path.is_file():
        raise FileNotFoundError(f"K-12 registry DB not found: {registry_db_path}")

    con = sqlite3.connect(f"file:{registry_db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = [
            dict(r)
            for r in con.execute(
                """
                SELECT asset_id, board, grade, subject, medium, title,
                       source_url, license_id, rights_status,
                       local_path, extracted_text_path, has_text_layer, extraction_status
                FROM resource_assets
                WHERE source_id = ?
                ORDER BY CAST(grade AS INTEGER), medium, title
                """,
                (ANUVAAD_SOURCE_ID,),
            ).fetchall()
        ]
    finally:
        con.close()

    by_grade: Dict[str, Dict[str, Any]] = {}
    for g in range(1, 13):
        by_grade[str(g)] = {
            "grade": g,
            "total_assets": 0,
            "languages": [],
            "has_english": False,
            "has_hindi": False,
            "english_url": "",
            "hindi_url": "",
            "downloaded_count": 0,
            "extracted_count": 0,
            "asset_ids": [],
        }

    langs_seen = set()
    for row in rows:
        g_key = str(row.get("grade") or "").strip()
        if g_key not in by_grade:
            continue
        bucket = by_grade[g_key]
        bucket["total_assets"] += 1
        bucket["asset_ids"].append(row["asset_id"])
        lang = str(row.get("medium") or "").strip()
        if lang:
            langs_seen.add(lang)
            if lang not in bucket["languages"]:
                bucket["languages"].append(lang)
        if lang.lower() == "english":
            bucket["has_english"] = True
            bucket["english_url"] = bucket["english_url"] or str(row.get("source_url") or "")
        if lang.lower() == "hindi":
            bucket["has_hindi"] = True
            bucket["hindi_url"] = bucket["hindi_url"] or str(row.get("source_url") or "")
        if str(row.get("local_path") or "").strip():
            bucket["downloaded_count"] += 1
        if str(row.get("extraction_status") or "").strip() not in ("", "not_started"):
            bucket["extracted_count"] += 1

    bilingual_grades = [int(g) for g, b in by_grade.items() if b["has_english"] and b["has_hindi"]]
    return {
        "schema_version": "aasha.anuvaad_k12_index.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_id": ANUVAAD_SOURCE_ID,
        "total_assets": len(rows),
        "grades_covered": sorted(int(g) for g, b in by_grade.items() if b["total_assets"] > 0),
        "bilingual_en_hi_grades": sorted(bilingual_grades),
        "languages": sorted(langs_seen),
        "rights_notice": "CC-BY-4.0-repository; underlying source rights require separate verification (conditional).",
        "by_grade": by_grade,
    }


def load_reusable_mechanics(operational_db_path: Path) -> List[Dict[str, Any]]:
    """Read-only load of verified `reusable_mechanics` from `aasha_operational.db`."""
    if not operational_db_path.is_file():
        return []
    con = sqlite3.connect(f"file:{operational_db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(
            """
            SELECT mechanic_id, source_artifact, category, hook_name, qa_rule4_safe
            FROM reusable_mechanics
            ORDER BY mechanic_id
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()


def _find_avr_file(avr_id: str, repo_root: Path) -> Optional[Path]:
    for rel in ("vendor_cache", "AASHA_Visual_Mass_Harvest_Phase3/resources"):
        d = repo_root / rel
        if d.is_dir():
            matches = sorted(d.glob(f"{avr_id}-*.html"))
            if matches:
                return matches[0]
    return None


def fuse_multi_widget_plan(
    topic: str,
    subject: str,
    text: str,
    repo_root: Path,
    operational_db_path: Optional[Path] = None,
    max_avr: int = 3,
    max_mech: int = 2,
) -> Dict[str, Any]:
    """Select up to `max_avr` complementary AVR-P301..P321 widgets + `max_mech` MECH-* hooks."""
    haystack = f"{topic} {subject} {text[:2500]}".lower()
    subj_norm = subject.lower().strip()

    scored: List[tuple[int, int, str, str, str]] = []
    for avr_id, avr_title, avr_subj, keywords in AVR_CATALOG_RULES:
        kw_hits = sum(
            1 for kw in keywords if re.search(rf"\b{re.escape(kw)}(?:s|es|ed|ing)?\b", haystack)
        )
        subj_bonus = 1 if (subj_norm and (subj_norm in avr_subj or avr_subj in subj_norm)) else 0
        total_score = kw_hits * 3 + subj_bonus
        scored.append((total_score, kw_hits, avr_id, avr_title, avr_subj))

    scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
    selected_avr: List[Dict[str, Any]] = []
    for total_score, kw_hits, avr_id, avr_title, avr_subj in scored:
        if len(selected_avr) >= max_avr:
            break
        if total_score <= 0 and len(selected_avr) >= 1:
            break
        avr_file = _find_avr_file(avr_id, repo_root)
        if not avr_file:
            continue
        raw_html = avr_file.read_text(encoding="utf-8", errors="ignore")
        main_match = re.search(r"<main>[\s\S]*?</main>", raw_html, re.IGNORECASE)
        markup = main_match.group(0) if main_match else f"<main><h3>{html_lib.escape(avr_title)}</h3></main>"
        markup = _sanitize_external_urls(markup)
        markup = markup.replace("confirm(", "void(").replace("alert(", "void(")
        markup = markup.replace("q.clearRect(", "if(!q)return;q.clearRect(")
        selected_avr.append({
            "id": avr_id,
            "title": avr_title,
            "domain": avr_subj,
            "file": avr_file.name,
            "score": total_score,
            "keyword_hits": kw_hits,
            "markup_bytes": len(markup.encode("utf-8")),
            "markup": markup,
        })

    # Reusable gamified assessment mechanics from aasha_operational.db
    op_db = operational_db_path or (repo_root / "aasha_operational.db")
    all_mechs = load_reusable_mechanics(op_db)
    by_id = {m["mechanic_id"]: m for m in all_mechs}
    preferred_ids = list(MECH_PRIORITY_BY_SUBJECT.get(subj_norm, ("MECH-ARENA-ROUNDS", "MECH-LPG-GLOSSARY-SAN")))
    for m in all_mechs:
        if m["mechanic_id"] not in preferred_ids:
            preferred_ids.append(m["mechanic_id"])

    selected_mechs: List[Dict[str, Any]] = []
    for mid in preferred_ids:
        if len(selected_mechs) >= max_mech:
            break
        if mid in by_id:
            selected_mechs.append(by_id[mid])

    return {
        "schema_version": "aasha.multi_widget_fusion.v1",
        "topic": topic,
        "subject": subj_norm,
        "avr_widgets": selected_avr,
        "avr_ids": [w["id"] for w in selected_avr],
        "mechanics": selected_mechs,
        "mechanic_ids": [m["mechanic_id"] for m in selected_mechs],
    }


def _safe_json_for_script(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</script>", "<\\/script>")


def _inject_multi_widget_dock(html_text: str, fusion: Dict[str, Any]) -> str:
    """Inject v2 offline-safe Multi-Widget (AVR + LPG 12 @keyframes + playable Cricket mini-game tab)."""
    payload = {
        "schema_version": "aasha.multi_widget_fusion.v2",
        "topic": fusion["topic"],
        "subject": fusion["subject"],
        "avr_ids": fusion["avr_ids"],
        "mechanic_ids": fusion["mechanic_ids"],
        "has_lpg_animations_12": True,
        "has_playable_cricket_tab": True,
        "avr_widgets": [
            {k: v for k, v in w.items() if k != "markup"} for w in fusion["avr_widgets"]
        ],
        "mechanics": fusion["mechanics"],
    }
    script_tag = f"<script>window.AASHA_MULTI_WIDGET_FUSION = {_safe_json_for_script(payload)};</script>"

    cards_html = []
    for idx, w in enumerate(fusion["avr_widgets"], 1):
        delay = round(idx * 0.08, 2)
        cards_html.append(
            f'<div class="aasha-mw-card" data-avr-id="{html_lib.escape(w["id"])}" style="animation-delay:{delay}s">'
            f'<div class="aasha-mw-head"><strong>Lab {idx}: {html_lib.escape(w["title"])}</strong> '
            f'<span class="aasha-mw-badge">{html_lib.escape(w["id"])} · score {w["score"]}</span></div>'
            f'<div class="aasha-mw-body">{w["markup"]}</div>'
            f'</div>'
        )
    mech_badges = " ".join(
        f'<span class="aasha-mw-mech" data-mech-id="{html_lib.escape(m["mechanic_id"])}">'
        f'{html_lib.escape(m["mechanic_id"])} ({html_lib.escape(m["category"])})</span>'
        for m in fusion["mechanics"]
    )

    topic_esc = html_lib.escape(fusion["topic"])
    dock_css = (
        "<style>"
        "@keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
        "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
        "@keyframes grow{from{height:14px}to{height:100%}}"
        "@keyframes dash{to{stroke-dashoffset:-32}}"
        "@keyframes shake{0%,100%{transform:translateX(0)}25%{transform:translateX(-4px)}75%{transform:translateX(4px)}}"
        "@keyframes fall{to{transform:translateY(110vh) rotate(680deg);opacity:.9}}"
        "@keyframes enterUp{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}"
        "@keyframes popIn{0%{opacity:0;transform:scale(.86)}100%{opacity:1;transform:scale(1)}}"
        "@keyframes drawLine{to{stroke-dashoffset:0}}"
        "@keyframes pulseOk{0%{box-shadow:0 0 0 0 rgba(16,185,129,.55)}100%{box-shadow:0 0 0 14px rgba(16,185,129,0)}}"
        "@keyframes ripple{to{transform:scale(2.6);opacity:0}}"
        "@keyframes sweepGlow{0%{left:-45%;opacity:0}50%{opacity:.45}100%{left:110%;opacity:0}}"
        "#aasha-multi-widget-dock{margin:18px auto;max-width:1020px;padding:16px;border-radius:16px;"
        "background:linear-gradient(135deg,#0f172a 0%,#1e293b 100%);color:#f8fafc;"
        "border:1px solid rgba(148,163,184,0.28);font-family:system-ui,-apple-system,sans-serif;"
        "animation:enterUp .45s ease both;position:relative;overflow:hidden;}"
        ".aasha-mw-topbar{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;}"
        ".aasha-mw-tabs{display:flex;gap:8px;flex-wrap:wrap;}"
        ".aasha-mw-tab{min-height:44px;padding:8px 16px;border-radius:10px;border:1px solid rgba(148,163,184,.35);"
        "background:rgba(30,41,59,.85);color:#e2e8f0;font-weight:600;cursor:pointer;font-size:13px;}"
        ".aasha-mw-tab.active{background:#0284c7;border-color:#38bdf8;color:#fff;animation:popIn .25s ease;}"
        ".aasha-mw-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px;margin-top:12px;}"
        ".aasha-mw-card{background:#fff;color:#0f172a;border:1px solid #cbd5e1;border-radius:12px;padding:10px;"
        "overflow:auto;max-height:380px;animation:enterUp .4s ease both;}"
        ".aasha-mw-card:hover{animation:bob 2.2s ease-in-out infinite;}"
        ".aasha-mw-head{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;font-size:13px;}"
        ".aasha-mw-badge{font-size:11px;padding:2px 8px;border-radius:999px;background:#e0f2fe;color:#0369a1;font-weight:600;}"
        ".aasha-mw-mech{font-size:11px;padding:3px 9px;border-radius:999px;background:rgba(56,189,248,.16);color:#7dd3fc;font-weight:600;}"
        ".aasha-mw-mechs{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;}"
        ".aasha-mw-panel{display:none;margin-top:12px;}.aasha-mw-panel.active{display:block;animation:fade .28s ease;}"
        ".aasha-ck-board{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:12px;}"
        ".aasha-ck-stat{background:rgba(15,23,42,.7);border:1px solid rgba(148,163,184,.25);border-radius:10px;padding:8px;text-align:center;}"
        ".aasha-ck-val{font-size:18px;font-weight:800;color:#38bdf8;}"
        ".aasha-ck-lbl{font-size:11px;color:#94a3b8;}"
        ".aasha-ck-qcard{background:#f8fafc;color:#0f172a;border-radius:12px;padding:14px;}"
        ".aasha-ck-opts{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:8px;margin-top:10px;}"
        ".aasha-ck-opt{min-height:44px;padding:10px 12px;border-radius:10px;border:1px solid #cbd5e1;background:#fff;"
        "color:#0f172a;font-weight:600;cursor:pointer;text-align:left;}"
        ".aasha-ck-opt.ok{background:#dcfce7;border-color:#16a34a;color:#14532d;animation:pulseOk .6s ease;}"
        ".aasha-ck-opt.bad{background:#fee2e2;border-color:#dc2626;color:#7f1d1d;animation:shake .35s ease;}"
        ".aasha-ck-msg{margin-top:10px;padding:8px 10px;border-radius:8px;font-size:13px;background:#e2e8f0;color:#0f172a;}"
        ".aasha-ck-btn{min-height:44px;margin-top:10px;padding:8px 16px;border-radius:10px;border:none;"
        "background:#0284c7;color:#fff;font-weight:700;cursor:pointer;}"
        ".aasha-ck-confetti{position:fixed;top:-12px;width:9px;height:14px;pointer-events:none;z-index:9999;animation:fall 1.8s linear forwards;}"
        "</style>"
    )

    dock_html = (
        dock_css
        + '<section id="aasha-multi-widget-dock" data-fusion-version="v2" aria-label="Interactive Multi-Widget Lab and Cricket Game">'
        + '<div class="aasha-mw-topbar">'
        + f'<div><div style="font-weight:800;font-size:16px;">AASHA Fusion Lab v2 — {topic_esc}</div>'
        + f'<div class="aasha-mw-mechs">{mech_badges}</div></div>'
        + '<div class="aasha-mw-tabs" role="tablist">'
        + '<button type="button" class="aasha-mw-tab active" data-mw-tab="labs" role="tab" aria-selected="true">Interactive Labs</button>'
        + '<button type="button" class="aasha-mw-tab" data-mw-tab="cricket" role="tab" aria-selected="false">Cricket Challenge</button>'
        + '</div></div>'
        + f'<div id="aasha-mw-panel-labs" class="aasha-mw-panel active"><div class="aasha-mw-grid">{"".join(cards_html)}</div></div>'
        + '<div id="aasha-mw-panel-cricket" class="aasha-mw-panel">'
        + '<div class="aasha-ck-board">'
        + '<div class="aasha-ck-stat"><div class="aasha-ck-val" id="aasha-ck-runs">0</div><div class="aasha-ck-lbl">Runs / स्कोर</div></div>'
        + '<div class="aasha-ck-stat"><div class="aasha-ck-val" id="aasha-ck-wkts">0/3</div><div class="aasha-ck-lbl">Wickets / विकेट</div></div>'
        + '<div class="aasha-ck-stat"><div class="aasha-ck-val" id="aasha-ck-balls">0/6</div><div class="aasha-ck-lbl">Balls / गेंद</div></div>'
        + '<div class="aasha-ck-stat"><div class="aasha-ck-val" id="aasha-ck-streak">0</div><div class="aasha-ck-lbl">Streak / लगातार</div></div>'
        + '</div>'
        + '<div class="aasha-ck-qcard">'
        + '<div id="aasha-ck-qen" style="font-weight:700;font-size:15px;"></div>'
        + '<div id="aasha-ck-qhi" style="font-size:13px;color:#475569;margin-top:4px;"></div>'
        + '<div id="aasha-ck-opts" class="aasha-ck-opts"></div>'
        + '<div id="aasha-ck-msg" class="aasha-ck-msg">Pick the right concept shot to score 4 or 6 runs! / सही उत्तर चुनें!</div>'
        + '<button type="button" id="aasha-ck-next" class="aasha-ck-btn">Next Ball / अगली गेंद</button>'
        + '</div></div></section>'
    )

    cricket_js = (
        "<script>(function(){"
        "var dock=document.getElementById('aasha-multi-widget-dock');if(!dock)return;"
        "var tabs=dock.querySelectorAll('.aasha-mw-tab');"
        "tabs.forEach(function(btn){btn.addEventListener('click',function(){"
        "var target=btn.getAttribute('data-mw-tab');"
        "tabs.forEach(function(b){var on=b===btn;b.classList.toggle('active',on);b.setAttribute('aria-selected',on?'true':'false');});"
        "var pl=document.getElementById('aasha-mw-panel-labs'),pc=document.getElementById('aasha-mw-panel-cricket');"
        "if(pl)pl.classList.toggle('active',target==='labs');"
        "if(pc)pc.classList.toggle('active',target==='cricket');"
        "});});"
        "function beep(freq,dur){try{var C=window.AudioContext||window.webkitAudioContext;if(!C)return;"
        "var ctx=new C(),o=ctx.createOscillator(),g=ctx.createGain();o.frequency.value=freq;o.connect(g);g.connect(ctx.destination);"
        "g.gain.setValueAtTime(0.08,ctx.currentTime);o.start();o.stop(ctx.currentTime+dur);}catch(e){}}"
        "function burst(){try{for(var i=0;i<14;i++){var d=document.createElement('div');d.className='aasha-ck-confetti';"
        "d.style.left=(Math.random()*95)+'%';d.style.background=['#38bdf8','#4ade80','#facc15','#fb7185'][i%4];"
        "document.body.appendChild(d);(function(el){setTimeout(function(){if(el&&el.parentNode)el.parentNode.removeChild(el);},1900);})(d);}}catch(e){}}"
        "var qs=[];"
        "try{var tln=window.AASHA_TLN||{};var nodes=tln.nodes||tln.NODES||[];"
        "for(var i=0;i<nodes.length;i++){var nd=nodes[i]||{};var q=nd.question||nd;"
        "if(q&&q.en&&Array.isArray(q.options_en)&&q.options_en.length>=2&&typeof q.correct_index==='number'){"
        "qs.push({en:String(q.en),hi:String(q.hi||''),opts:q.options_en.map(String),c:q.correct_index,hint:String(q.hint_en||'Re-check the concept card.')});}"
        "}}catch(e){}"
        "if(qs.length<3){var topic=" + _safe_json_for_script(fusion["topic"]) + ";"
        "qs=[{en:'In '+topic+', why do we test concepts step by step?',hi:topic+' में अवधारणा की जाँच चरण-दर-चरण क्यों करते हैं?',"
        "opts:['To verify understanding with evidence','To skip all textbook examples','To guess randomly','To ignore mistakes'],c:0,hint:'TEAS requires verified evidence, not guesses.'},"
        "{en:'Which action shows true mastery rather than just clicking?',hi:'कौन-सा कार्य केवल क्लिक करने के बजाय असली समझ दिखाता है?',"
        "opts:['Explaining why distractors are wrong','Clicking fast for points','Closing hints without reading','Repeating random taps'],c:0,hint:'Understanding why wrong options fail proves mastery.'},"
        "{en:'If an offline simulation lab works without internet, what does that ensure?',hi:'यदि सिमुलेशन लैब बिना इंटरनेट के चलती है, तो इससे क्या सुनिश्चित होता है?',"
        "opts:['Any student can learn anywhere','Ads must load first','Data is lost immediately','Only online videos work'],c:0,hint:'Offline HTML5 packs work anywhere.'}];}"
        "var st={runs:0,wkts:0,balls:0,correct:0,streak:0,idx:0,answered:false,maxBalls:6,maxWkts:3};"
        "function emitTeas(ok,runs){try{window.dispatchEvent(new CustomEvent('aasha:teas',{detail:{source:'MECH-CRICKET-INNINGS',ok:ok,runs:runs,balls:st.balls,correct:st.correct,streak:st.streak,evidenceOnly:true}}));}catch(e){}}"
        "function paint(){var r=document.getElementById('aasha-ck-runs'),w=document.getElementById('aasha-ck-wkts'),"
        "b=document.getElementById('aasha-ck-balls'),s=document.getElementById('aasha-ck-streak');"
        "if(r)r.textContent=st.runs;if(w)w.textContent=st.wkts+'/'+st.maxWkts;if(b)b.textContent=st.balls+'/'+st.maxBalls;if(s)s.textContent=st.streak;}"
        "function render(){st.answered=false;var qe=document.getElementById('aasha-ck-qen'),qh=document.getElementById('aasha-ck-qhi'),"
        "oe=document.getElementById('aasha-ck-opts'),mg=document.getElementById('aasha-ck-msg');"
        "if(st.balls>=st.maxBalls||st.wkts>=st.maxWkts){if(qe)qe.textContent='Innings Complete! Accuracy: '+st.correct+'/'+st.balls;"
        "if(qh)qh.textContent='पारी समाप्त! कुल रन: '+st.runs+' (मास्टरी केवल सटीकता से तय होती है)';"
        "if(oe)oe.innerHTML='';if(mg)mg.textContent='Press Next Ball to start a new innings.';"
        "try{if(window.AASHA_CUSTOM_PDF_TELEMETRY&&window.AASHA_CUSTOM_PDF_TELEMETRY.reportCompletion){"
        "window.AASHA_CUSTOM_PDF_TELEMETRY.reportCompletion({mode:'cricket_v2',runs:st.runs,correct:st.correct,balls:st.balls});}}catch(e){}return;}"
        "var cur=qs[st.idx%qs.length];if(qe)qe.textContent='Ball '+(st.balls+1)+': '+cur.en;if(qh)qh.textContent=cur.hi;"
        "if(oe){oe.innerHTML='';cur.opts.forEach(function(opt,oi){var bt=document.createElement('button');bt.type='button';bt.className='aasha-ck-opt';bt.textContent=opt;"
        "bt.addEventListener('click',function(){if(st.answered)return;st.answered=true;st.balls+=1;"
        "if(oi===cur.c){st.correct+=1;st.streak+=1;var pts=st.streak>=2?6:4;st.runs+=pts;bt.classList.add('ok');"
        "if(mg)mg.textContent=(pts===6?'SIX! ':'FOUR! ')+'Great concept shot! (+'+pts+' runs, verified evidence recorded)';beep(660,0.14);burst();emitTeas(true,pts);}"
        "else{st.wkts+=1;st.streak=0;bt.classList.add('bad');"
        "if(mg)mg.textContent='WICKET! Hint: '+cur.hint;beep(190,0.22);emitTeas(false,0);}paint();});oe.appendChild(bt);});}paint();}"
        "var nb=document.getElementById('aasha-ck-next');if(nb)nb.addEventListener('click',function(){"
        "if(st.balls>=st.maxBalls||st.wkts>=st.maxWkts){st={runs:0,wkts:0,balls:0,correct:0,streak:0,idx:st.idx+1,answered:false,maxBalls:6,maxWkts:3};}"
        "else{st.idx+=1;}render();});render();"
        "})();</script>"
    )

    out = html_text
    if "</body>" in out:
        out = out.replace("</body>", f"{dock_html}\n{cricket_js}\n{script_tag}\n</body>", 1)
    else:
        out = f"{out}\n{dock_html}\n{cricket_js}\n{script_tag}"
    return out


def build_k12_fusion_plan_and_prototype(
    repo_root: Path,
    output_dir: Path,
    registry_db_path: Optional[Path] = None,
    operational_db_path: Optional[Path] = None,
    prototype_grade: int = 8,
    prototype_subject: str = "science",
    prototype_title: str = "Circuits, Heat and Force — K-12 Multi-Widget Fusion",
    prototype_text: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate K-12 Anuvaad readiness matrix (Grades 1-12) + 1 fused multi-widget HTML5 prototype."""
    reg_db = registry_db_path or (repo_root / "data" / "k12_resource_registry.sqlite3")
    op_db = operational_db_path or (repo_root / "aasha_operational.db")
    output_dir.mkdir(parents=True, exist_ok=True)

    k12_index = load_anuvaad_k12_index(reg_db)
    # Build deterministic sample fusion plan for every grade 1..12
    grade_seeds = {
        1: ("maths", "Counting and Number Line Fun — numbers 1 to 20"),
        2: ("maths", "Shapes, Patterns and Measuring Length with a Ruler"),
        3: ("evs", "Our Families, Community Map and Soil Layers"),
        4: ("maths", "Fractions in the Kitchen, Roti Pieces and Ratios"),
        5: ("maths", "Distance, Speed, Bar Charts and Data Tables"),
        6: ("science", "Water Cycle, Evaporation, Condensation and Circuits"),
        7: ("science", "Heat, Temperature, Particles and Food Chain"),
        8: ("science", "Force, Spring Motion, Pressure and Atoms"),
        9: ("science", "Motion, Projectile Trajectory, Force and Energy"),
        10: ("science", "Electric Circuit, Ohm Law, Switch and Logic"),
        11: ("maths", "Coordinate Grid, Graphs, Statistics and Functions"),
        12: ("cs", "Binary Logic Gates, Algorithms and System Flow"),
    }
    grade_fusion_matrix: List[Dict[str, Any]] = []
    for g in range(1, 13):
        subj, sample_topic = grade_seeds[g]
        fp = fuse_multi_widget_plan(sample_topic, subj, sample_topic, repo_root, op_db, max_avr=3, max_mech=2)
        g_info = k12_index["by_grade"][str(g)]
        grade_fusion_matrix.append({
            "grade": g,
            "anuvaad_total_assets": g_info["total_assets"],
            "bilingual_en_hi": bool(g_info["has_english"] and g_info["has_hindi"]),
            "languages": g_info["languages"],
            "sample_subject": subj,
            "sample_topic": sample_topic,
            "avr_ids": fp["avr_ids"],
            "mechanic_ids": fp["mechanic_ids"],
            "status": "READY_FOR_CORPUS_FETCH" if (g_info["has_english"] and g_info["has_hindi"]) else "PARTIAL",
        })

    sample_text = prototype_text or (
        f"Chapter 1: {prototype_title}\n"
        "An electric circuit uses a battery, switch, and bulb to move current safely. "
        "Resistance and voltage follow Ohm's law: V = I * R. For example, if current is 2 A and resistance is 6 ohm, voltage is 12 V.\n"
        "Heat flows from warmer particles to cooler particles, raising temperature until equilibrium. "
        "A spring stretches when a force pulls it, illustrating elastic motion.\n"
        "Exercise 1: Calculate the voltage when I = 2 A and R = 6 ohm.\n"
        "Exercise 2: Explain what happens when a circuit switch is opened.\n"
        "Exercise 3: Compare particle motion in a warm liquid and a cold solid.\n"
    )
    fusion = fuse_multi_widget_plan(
        prototype_title, prototype_subject, sample_text, repo_root, op_db, max_avr=3, max_mech=2
    )
    proto_dir = output_dir / f"g{prototype_grade:02d}_fusion_proto"
    compiled = compile_book_to_html_modules(
        book_text=sample_text,
        title=prototype_title,
        subject=prototype_subject,
        grade=prototype_grade,
        board="NCERT",
        chapter_id=f"ANUVAAD_G{prototype_grade:02d}_{prototype_subject.upper()}_FUSION_01",
        output_dir=proto_dir,
        repo_root=repo_root,
    )

    arena_path = Path(compiled["arena_html"])
    fused_arena = _inject_multi_widget_dock(arena_path.read_text(encoding="utf-8"), fusion)
    fused_path = proto_dir / arena_path.name.replace("_Arena.html", "_FusedArena.html")
    fused_path.write_text(fused_arena, encoding="utf-8")

    fused_bytes = fused_path.stat().st_size
    ext_hits = len(re.findall(r'(?:src|href)\s*=\s*["\']https?://', fused_arena, re.I))
    ok = (
        bool(compiled.get("ok"))
        and fused_bytes < 20 * 1024 * 1024
        and ext_hits == 0
        and len(fusion["avr_ids"]) >= 2
        and len(fusion["mechanic_ids"]) >= 1
    )

    manifest = {
        "schema_version": "aasha.anuvaad_k12_fusion_manifest.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "release_gate": "PENDING_REVIEW",
        "teacher_approved": False,
        "anuvaad_k12_summary": {
            "total_assets": k12_index["total_assets"],
            "grades_covered": k12_index["grades_covered"],
            "bilingual_en_hi_grades": k12_index["bilingual_en_hi_grades"],
            "languages": k12_index["languages"],
        },
        "grade_fusion_matrix": grade_fusion_matrix,
        "prototype": {
            "ok": ok,
            "grade": prototype_grade,
            "subject": prototype_subject,
            "title": prototype_title,
            "fused_arena_html": str(fused_path),
            "fused_arena_bytes": fused_bytes,
            "under_20mib": fused_bytes < 20 * 1024 * 1024,
            "zero_external_urls": ext_hits == 0,
            "external_url_hits": ext_hits,
            "avr_ids": fusion["avr_ids"],
            "mechanic_ids": fusion["mechanic_ids"],
            "source_exercise_count": compiled.get("source_exercise_count"),
            "contract_exercise_count": compiled.get("contract_exercise_count"),
        },
    }
    manifest_path = output_dir / "ANUVAAD_K12_FUSION_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest
